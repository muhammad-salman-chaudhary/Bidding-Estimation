import pandas as pd
from app.services.utils import normalize_description, get_category_mapping, find_top_matches, find_perfect_match_enhanced

from app.services.llm_openai import OpenAILLM
llm = OpenAILLM()

def matchSKU(input_df, db_df, market):
    # Make a proper copy to avoid SettingWithCopyWarning and indexing issues
    input_df = input_df.copy()
    
    # Store original database for reference
    original_db_df = db_df.copy()
    
    # Filter db market wise (hardcode to ATLANTA market for now)
    db_df = db_df[ db_df["Market"] == market ] # market

    # Add columns for match
    input_df["Matched_SKU_Nbr"] = ""
    input_df["Matched_SKU_Nbr-2"] = ""
    input_df["Matched_SKU_Nbr-3"] = ""

    input_df["Matched_SKU_Desc"] = ""
    input_df["Matched_SKU_Desc-2"] = ""
    input_df["Matched_SKU_Desc-3"] = ""

    input_df["Matched_Norm_SKU_Desc"] = ""
    input_df["Matched_Norm_SKU_Desc-2"] = ""
    input_df["Matched_Norm_SKU_Desc-3"] = ""

    input_df["Match_Score"] = ""
    input_df["Review_Flag"] = ""
    input_df["Edited_Description"] = ""
    input_df["Product_Family"] = ""

    thresh = 70 # Score Threshold below which review flag is raised

    headings = ["DIRECT SHIP LIST", "CONNECTIONS", "FRAMING", "INSULATION", "DRYWALL", "PAINT", "WALL TILES", "FLOORING", "SIDING", "ROOFING", "DOORS", "WINDOWS", "TRIMS", "EXTERIOR FINISHES", "LUMBER", "SHEATHING", "FLOOR FINISHES", "METAL AWNING", "WALL TILE"]
    excluded_headings = ["PAINT", "WALL TILES", "FLOORING", "FLOOR FINISHES", "DOORS", "WINDOWS", "WALL TILE"] 
    excluded_desc = ["Taping", "Mudding", "Screws"]
    add_headings = ["DRYWALL", "SHEATHING", "SIDING", "ROOFING","TRIMS"]
    headings_with_class = ["DRYWALL", "INSULATION", "SHEATHING"] 

    # Product Family Renaming
    lumber = ["DIMENSIONAL LUMBER","PRESSURE TREATED/DECKING","ENGINEERED WOOD PRODUCTS"]
    panel = ["PLYWOOD","GYPSUM"]
    roofing = ["EXTERIOR ROOFING PROJECT","ROOFING"]
    ewp = ["ENGINEERED WOOD PRODUCTS"]
    
    # Add Class and sub class to Descriptions string
    db_df["SKU Desc with class"] = (
        db_df["Class Desc"].fillna('') + ' ' +
        db_df["Sub Class Desc"].fillna('') + ' ' +
        db_df["SKU Desc"].fillna('')
    )
    
    # Also add to original database for reference
    original_db_df["SKU Desc with class"] = (
        original_db_df["Class Desc"].fillna('') + ' ' +
        original_db_df["Sub Class Desc"].fillna('') + ' ' +
        original_db_df["SKU Desc"].fillna('')
    )
    
    # Fill column Edited Descriptions of input_df
    current_heading = None
    for idx, row in input_df.iterrows():
        desc = row["DESCRIPTION"]
        if not desc or pd.isna(desc):
            continue
        
        # Check if the row is a heading
        if desc in headings:
            current_heading = desc
            input_df.at[idx, "Edited_Description"] = desc
            continue
        
        # Skip processing for products under excluded headings
        if current_heading in excluded_headings:
            continue

        if desc in excluded_desc:
            continue

        if current_heading in add_headings:
            desc = f"{current_heading} {desc}" 
        input_df.at[idx, "Edited_Description"] = desc


    # Normalize descriptions
    input_df["Norm_Desc"] = input_df["Edited_Description"].apply(normalize_description)
    db_df["Norm_SKU_Desc"] = db_df["SKU Desc"].apply(normalize_description) 
    db_df["Norm_SKU_Desc with class"] = db_df["SKU Desc with class"].apply(normalize_description)
    
    # Also add normalized columns to original database for reference
    original_db_df["Norm_SKU_Desc"] = original_db_df["SKU Desc"].apply(normalize_description)
    original_db_df["Norm_SKU_Desc with class"] = original_db_df["SKU Desc with class"].apply(normalize_description)

    # For quick access
    sku_desc_list = db_df["Norm_SKU_Desc"].tolist()
    sku_desc_list_with_class = db_df["Norm_SKU_Desc with class"].tolist()

    # Get category mapping
    category_mapping_dict = get_category_mapping()
    
    current_heading = None

    # desc = input_df["Norm_Desc"][17]
    # print('>>>>> ', desc)
    # s = llm.llm_similarity_score(input_desc=desc, output_desc=sku_desc_list[0])  
    # s = llm.llm_similarity_scores(input_desc=desc, output_descs=sku_desc_list)    
    # s = llm.llm_remove_dissimilar(input_desc=desc, output_descs=sku_desc_list)        
    # print(s)
    # Iterate over input descriptions
    for idx, row in input_df.iterrows():
        desc = row["Norm_Desc"]
        if not desc:
            continue

        # Check if the row is a heading
        if desc in headings:
            current_heading = desc
            continue

        qty_with_wastage = row["QTY WITH WASTAGE"]
        unit = row["UNIT"]
        if pd.isna(qty_with_wastage) or pd.isna(unit):
            continue

        # Skip processing for products under excluded headings
        if current_heading in excluded_headings:
            continue
        if desc in excluded_desc:
            continue

        # Get category mapping for current heading
        category_mapping = category_mapping_dict.get(current_heading) if current_heading else None

        # Try enhanced matching first for problematic categories
        enhanced_match = find_perfect_match_enhanced(desc, db_df, current_heading, llm, category_mapping)
        
        if enhanced_match:
            # Use the enhanced match result
            top_matches = [(enhanced_match['db_idx'], enhanced_match['score'])]
            print(f"Enhanced match found for '{desc}': {enhanced_match['reasoning']}")
        else:
            # Fall back to original matching logic
            if current_heading in headings_with_class:
                top_matches = find_top_matches(desc, sku_desc_list_with_class, db_df, topn=3, category_mapping=category_mapping, original_db_df=original_db_df)
            else:
                top_matches = find_top_matches(desc, sku_desc_list, db_df, topn=3, category_mapping=category_mapping, original_db_df=original_db_df)
            
            top_matches_curated = []
            for x in top_matches:
                db_idx = x[0]
                if db_idx in original_db_df.index:
                    source_db = original_db_df
                else:
                    source_db = db_df
                if current_heading in headings_with_class:
                    out_desc = source_db.iloc[db_idx]["Norm_SKU_Desc with class"]
                else:
                    out_desc = source_db.iloc[db_idx]["Norm_SKU_Desc"]
                if x[1] != 0: # Check for score not 0
                    add = llm.llm_check_similar(desc, out_desc)
                    if add:
                        top_matches_curated.append(x)
                    else:
                        print(desc, 'is not similar to', out_desc)
                # top_matches_curated.append(x)

            top_matches = top_matches_curated
        
        if top_matches:
            for rank, (db_idx, score) in enumerate(top_matches, start=1):
                # Assign results if score is good enough
                if rank == 1:
                    if score == 0: # Check to give '' for score 0
                        input_df.at[idx, "Match_Score"] = 0
                        continue
                    elif score < thresh:  # Raise flag for manual review needed when (0 < score < threshold)
                        input_df.at[idx, "Review_Flag"] = 1
                    input_df.at[idx, "Match_Score"] = round(score, 1)  # only for top-1
                    
                    # Use the correct database based on index
                    if db_idx in original_db_df.index:
                        source_db = original_db_df
                    else:
                        source_db = db_df
                    
                    input_df.at[idx, "Matched_SKU_Nbr"] = source_db.iloc[db_idx]["SKU Nbr"]
                    input_df.at[idx, "Matched_SKU_Desc"] = source_db.iloc[db_idx]["SKU Desc"]
                    if current_heading in headings_with_class:
                        input_df.at[idx, "Matched_Norm_SKU_Desc"] = source_db.iloc[db_idx]["Norm_SKU_Desc with class"]
                    else:
                        input_df.at[idx, "Matched_Norm_SKU_Desc"] = source_db.iloc[db_idx]["Norm_SKU_Desc"]
                        
                    # --- Renaming Product Family ---
                    family = source_db.iloc[db_idx]["Class Desc"]  # Use the correct database
                    family = "Lumber" if family in lumber else family
                    family = "Roofing" if family in roofing else family
                    family = "Panel" if family in panel else family
                    family = "EWP" if family in ewp else family
                    input_df.at[idx, "Product_Family"] = family  # only for top-1
                elif rank == 2:
                    # Use the correct database based on index
                    if db_idx in original_db_df.index:
                        source_db = original_db_df
                    else:
                        source_db = db_df
                    
                    input_df.at[idx, "Matched_SKU_Nbr-2"] = source_db.iloc[db_idx]["SKU Nbr"]
                    input_df.at[idx, "Matched_SKU_Desc-2"] = source_db.iloc[db_idx]["SKU Desc"]
                    input_df.at[idx, "Matched_Norm_SKU_Desc-2"] = source_db.iloc[db_idx]["Norm_SKU_Desc"]
                elif rank == 3:
                    # Use the correct database based on index
                    if db_idx in original_db_df.index:
                        source_db = original_db_df
                    else:
                        source_db = db_df
                    
                    input_df.at[idx, "Matched_SKU_Nbr-3"] = source_db.iloc[db_idx]["SKU Nbr"]
                    input_df.at[idx, "Matched_SKU_Desc-3"] = source_db.iloc[db_idx]["SKU Desc"]
                    input_df.at[idx, "Matched_Norm_SKU_Desc-3"] = source_db.iloc[db_idx]["Norm_SKU_Desc"]
    
    input_df["Product_Family"] = input_df["Product_Family"].apply(lambda x: x[0]+ x[1:].lower() if isinstance(x, str) and x!='' and x!="EWP"  else x)

    return input_df
