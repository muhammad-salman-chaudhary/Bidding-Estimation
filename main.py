import pandas as pd
import re
from rapidfuzz import process, fuzz
import math
from fpdf import FPDF 

def normalize_description(desc: str) -> str:
    """Clean and normalize product description text."""
    if pd.isna(desc):
        return ""
    desc = str(desc).upper()

    # Standardize R-value (e.g., R-15 -> R15)
    desc = re.sub(r'R-(\d+)', r'R\1', desc)

    # print(desc, end=' >>\t')
    
    # Replace PT with Pressure Treated and Ice & Water Shield with WeatherShield
    desc = re.sub(r'([\s\d])?PT\b', r'\1PRESSURE TREATED', desc)
    desc = re.sub(r'([\s\d])?ICE & WATER SHIELD\b', r'\1WEATHERSHIELD', desc)

    # Replace PLY with PLYWOOD
    # desc = re.sub(r'([\s\d])?SHEATHING PLY\b', r'\1SHEATHING PLYWOOD', desc)

    # Replace mixed fractions with decimal equivalent
    for match in re.findall(r"((\d+)[\s-](\d+)/(\d+))", desc):
        if int(match[3]) != 0:
            desc = re.sub(match[0], str(int(match[1]) + ( int(match[2]) /  int(match[3]) )), desc)
            
    # Replace normal fractions with decimal equivalent
    for match in re.findall(r"((\d+)/(\d+))", desc):
        if int(match[1]) != 0:
            decimal_value = ( int(match[1]) /  int(match[2]) )
            desc = re.sub(match[0], str(decimal_value), desc)
            
    # Handle (6'-0""W x 5'-0""H)
    # Convert 6'-6" to 6.5 FT and 6'-0" to 6 FT  
    for match in re.findall(r"((\d+)'[\s-](\d+\.?\d*)\")", desc):
        feet = int(match[1]) + ( float(match[2]) /  12 )
        desc = re.sub(match[0], f'{int(feet) if feet == int(feet) else round( feet, 2 )} FT', desc)
    ## Convert All inches to feet 6" to 0.5 FT  
#    for m,match in zip(re.findall(r'\b\d+\.?\d*(?:"|IN|IN\.)\b', desc), re.findall(r'\b(\d+\.?\d*)(?:"|IN|IN\.)\b', desc)):
#        feet = ( int(match[0]) /  12 )
#        desc = re.sub(m, f'{int(feet) if feet == int(feet) else round( feet, 2 )} FT', desc)
    
    # Replace feet notations with FT
    desc = desc.replace("'", " FT ")
    desc = re.sub(r'(\d+)\s?FEET\.?', r'\1 FT ', desc)
    desc = re.sub(r'(\d+)\s?FT\.?', r'\1 FT ', desc)
    
    # Replace multiple spaces with single space
    desc = re.sub(r'\s+', r' ', desc)
    
    if ("DRYWALL" in desc):
        for match in re.findall(r'((\d+\.?\d*)\s?(?:"|IN|IN\.))', desc):
            desc = re.sub(match[0], f'{float(match[1])} FT', desc)
    
    # if ("SHEATHING" in desc) and not("PLYWOOD" in desc):
    #     desc = re.sub(r'([\s\d])?SHEATHING\b', r'\1SHEATHING PLYWOOD', desc)

    # Remove inches (IN, IN., ")
    desc = re.sub(r'(\d+)\s*IN(?![A-WYZ])\.?', r'\1 ', desc)
    desc = desc.replace('"', ' ')
    
    # Ensure spacing around X (When space may or may not exist on either side) (May be 2x2 or 2x2x2)
    #desc = re.sub(r'(\d)\s?[X×]\s?(\d)', r'\1 X \2', desc)
    matches = re.findall(r'(?=((\d+\.?\d*)\s?(?:FT)?\s?W?H?\s?[X×]\s?(\d+\.?\d*)\s?(FT)?\s?W?H?))', desc)
    for match in matches:
        desc = re.sub(match[0], f'{match[1]} X {match[2]} {match[3]}', desc)
    
    # Collapse multiple spaces
    desc = re.sub(r'\s+', ' ', desc)
    
    # Remove spaces between # and number, Add # for Grade when number 
    desc = re.sub(r"#\s+(\d)", r"#\1", desc)
    
    # Convert 2x4x6 to 2x4 0.5 FT and 2x4x6 FT to 2x4 6 FT  
    matches = re.findall(r'((\d+\.?\d*)\s?X\s?(\d+\.?\d*)\s?(FT)?\s?X\s?(\d+\.?\d*)\s?(FT)?)', desc)
    for match in matches:
        feet = float(match[4])
        if match[5] == '':
            feet = ( float(match[4]) /  12 )
        desc = re.sub(match[0], f'{match[1]} X {match[2]} {match[3]} {int(feet) if feet == int(feet) else round( feet, 2 )} FT ', desc)
    
    # Clean Junk (. is important for decimal numbers)
    desc = re.sub(r'[^A-Z0-9\s#.]', ' ', desc)
    
    # Collapse multiple spaces again
    desc = re.sub(r'\s+', ' ', desc)
        
    return desc.strip()

def parse_description(desc: str):
    """
    Parse description into structured parts:
    - dimension: tuple(width, height)
    - length: length in feet (if found)
    - thickness: thickness (number not part of X, FT, IN, grade)
    - grade: string
    - r_value: R-value (e.g., R15)
    - insulation_type: insulation type e.g BATT
    """
    r_value = None
    r_value_span = None
    insulation_type = None

    if ("INSULATION" in desc):
        # --- R-value ---
        r_match = re.search(r'R(\d+\.?\d*)', desc, re.IGNORECASE)
        if r_match:
            r_value = f"R{r_match.group(1)}"
            r_value_span = r_match.span(1)
        # --- Insulation Type ---
        insulation_map = {
            "ECOBATT": "ECOBATT",   
            "BATT": "BATT",
            "ROLL": "ROLL",
            "SPRAY FOAM": "SPRAY FOAM",
            "TYVEK": "TYVEK",
            "FOAMULAR": "FOAM",
            "EPS POLY": "FOAM",
            "ISO R-MATTE": "FOAM"
        }

        desc_upper = desc.upper()
        insulation_type = None
        for k, v in insulation_map.items():
            if k in desc_upper:
                insulation_type = v
                break

    # --- Dimension ---
    dim = None
    dim_spans = []
    # First try simple "2 x 4" form
    dim_match = re.search(r'(\d+\.?\d*)\s*[X]\s*(\d+\.?\d*)\b', desc, re.IGNORECASE)
    if dim_match:
        dim = (float(dim_match.group(1)), float(dim_match.group(2)))
        dim_spans = [dim_match.span(1), dim_match.span(2)]  # store positions

    # --- Length ---
    length = None
    length_span = None
    len_match = re.search(r'(?<!X)\s(\d+\.?\d*)\s*(?:FT|\'|FEET)', desc, re.IGNORECASE)
    if len_match:
        length = float(len_match.group(1))
        length_span = len_match.span(1)  # store position

    # --- Grade ---
    grade = None
    grade_span = None
    grade_match = re.search(r'#\s*(\d+\.?\d*)', desc)
    if grade_match:
        grade = f"#{grade_match.group(1)}"
        grade_span = grade_match.span(1)

    # --- Thickness ---
    thickness = None
    for num in re.finditer(r'\b(\d+\.?\d*)\b', desc):
        val = float(num.group(1))
        span = num.span(1)

        end = num.end()
        # Skip if followed by FT, FEET, IN, X
        if re.match(r'\s*(FT|FEET|\'|IN|X)', desc[end:], re.IGNORECASE):
            continue

        # Skip if part of dimension
        if any(span == ds for ds in dim_spans):
            continue

        # Skip if part of length
        if length_span and span == length_span:
            continue

        # Skip if part of grade
        if grade_span and span == grade_span:
            continue

        # Skip if part of R-value
        if r_value_span and span == r_value_span:
            continue

        # If passed all checks, this is thickness
        thickness = val
        break
    
    return {
        "dimension": dim,
        "length": length,
        "grade": grade,
        "thickness": thickness,
        "r_value": r_value,
        "insulation_type": insulation_type
    }

def round_nearest_half_or_int(val):
    """Round 3.5 -> 4, keep integers as-is."""
    if val % 1 == 0: 
        return val
    # return round(val)
    return int(math.floor(val + 0.5))

def hybrid_score(input_desc, candidate_desc):
    # Fuzzy similarity
    fuzzy_score = fuzz.token_sort_ratio(input_desc, candidate_desc)
    r_value_score = 0
    insulation_dim_score = 0
    insulation_type_score = 0
    insulation_score = 0
    # Keyword boost
    keywords = ["LVL", "SYP", "SPF", "TYVEK", "WRAP", "TRIM", "CORNER", "POST", "LSU", "PRESSURE", "TREATED", "HF", "SP", "DRYWALL", "OSB", "HTT4","GUTTER","ASPHALT","WEATHERSHIELD","VALLEY","RIDGE CAP", "HARDIE", "BATT", "ROLL", "SPRAY FOAM"]
    keyword_score = sum(1 for k in keywords if k in input_desc and k in candidate_desc) * 30

    input_parsed = parse_description(input_desc)
    candidate_parsed = parse_description(candidate_desc)

    if ("DRYWALL" in input_desc) and input_parsed["dimension"] and candidate_parsed["dimension"] and input_parsed["length"] and candidate_parsed["length"]:
        input_dims = ( input_parsed["dimension"][0], input_parsed["dimension"][1], input_parsed["length"] )
        candidate_dims = ( candidate_parsed["dimension"][0], candidate_parsed["dimension"][1], candidate_parsed["length"] )
        if sorted(input_dims) != sorted(candidate_dims):
            return 0
    elif ("INSULATION" in input_desc):
        print(f"input desc: {input_desc} and candidate desc: {candidate_desc}")
        r_value_score=0
        if not("INSULATION" in candidate_desc):
            return 0
        if (input_parsed["r_value"] != candidate_parsed["r_value"]) and (not (input_parsed["r_value"] is None)):
            return 0
        r_value_score = 100
        if (input_parsed["insulation_type"] == candidate_parsed["insulation_type"]):
            insulation_type_score = 100
        if not(input_parsed["dimension"] is None):
            if (input_parsed["dimension"][0] in candidate_parsed["dimension"]) or (input_parsed["dimension"][1] in candidate_parsed["dimension"]):
                insulation_dim_score = 300
        elif (input_parsed["thickness"] is not None) and (candidate_parsed["dimension"] is not None):
            if (candidate_parsed["dimension"] is not None) and (input_parsed["thickness"] in candidate_parsed["dimension"]):
                insulation_dim_score = 300
            elif (input_parsed["thickness"] in (round(candidate_parsed["dimension"][0]), round(candidate_parsed["dimension"][1]))):
                insulation_dim_score = 200
            elif (input_parsed["thickness"] in (round(candidate_parsed["dimension"][0])+1, round(candidate_parsed["dimension"][1])+1)):
                insulation_dim_score = 100
        insulation_score = r_value_score + insulation_dim_score + insulation_type_score
    else:
        # --- Dimension + Hardie fallback ---
        if (("HARDIE" in input_desc) or ("SEAL" in input_desc) and ("SILL" in input_desc)):
            if input_parsed["dimension"] and candidate_parsed["dimension"]:
                if input_parsed["dimension"] != candidate_parsed["dimension"]:
                    # retry with rounded dims
                    inp_dim_rounded = tuple(round_nearest_half_or_int(v) for v in input_parsed["dimension"])
                    cand_dim_rounded = tuple(round_nearest_half_or_int(v) for v in candidate_parsed["dimension"])
                    if inp_dim_rounded != cand_dim_rounded:
                        return 0
        else:
            if (input_parsed["dimension"] != candidate_parsed["dimension"]) and (not (input_parsed["dimension"] is None)):
                return 0
            
        if (input_parsed["length"] != candidate_parsed["length"]) and (not (input_parsed["length"] is None)):
            return 0
        if (input_parsed["thickness"] != candidate_parsed["thickness"]) and (not (input_parsed["thickness"] is None)):
                return 0
        
    grade_score = 10 if input_parsed["grade"] and candidate_parsed["grade"] and input_parsed["grade"] == candidate_parsed["grade"] else 0
    # Weighted total
    # return fuzzy_score * 0.5 + keyword_score * 0.3 + dimension_score * 0.2
    return  fuzzy_score + keyword_score + grade_score + insulation_score

def find_best_match(desc, sku_list, db_df):
    # Step 1: Get top fuzzy matches
    fuzzy_matches = process.extract(desc, sku_list, scorer=fuzz.token_sort_ratio, limit=10)

    # Step 2: Apply hybrid scoring
    best_score = -1
    best_idx = None
    for candidate, _, db_idx in fuzzy_matches:
        cand_desc = db_df.at[db_idx, "Norm_SKU_Desc"]
        score = hybrid_score(desc, cand_desc)  # custom scorer
        if score > best_score:
            best_score = score
            best_idx = db_idx
    return best_idx, best_score

def find_top_matches(desc, sku_list, db_df, topn=3):
    """Return top N matches with hybrid scoring."""
    fuzzy_matches = process.extract(desc, sku_list, scorer=fuzz.token_sort_ratio, limit=15)

    scored_matches = []
    for candidate, _, db_idx in fuzzy_matches:
        cand_desc = sku_list[db_idx] #db_df.at[db_idx, "Norm_SKU_Desc"]
        score = hybrid_score(desc, cand_desc)
        scored_matches.append((db_idx, score))

    # Sort by hybrid score
    scored_matches.sort(key=lambda x: x[1], reverse=True)
    
    # Return top N
    return scored_matches[:topn]

# Load files
input_file = 'docs/Takeoff - 510 Dice Street, Lot 5 Block 2, G.T. Sullivans Addition (1).xlsx'
db_file = 'docs/D21 D22 Assortments ATL DFW (2).xlsx'

input_df = pd.read_excel(input_file, sheet_name="OVERALL SUMMARY")
db_df = pd.read_excel(db_file)

# Filter db market wise (hardcode to ATLANTA market for now)
db_df = db_df[ db_df["Market"] == "ATLANTA" ] 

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

thresh = 30 # Score Threshold below which review flag is raised

headings = ["DIRECT SHIP LIST", "CONNECTIONS", "FRAMING", "INSULATION", "DRYWALL", "PAINT", "WALL TILES", "FLOORING", "SIDING", "ROOFING", "DOORS", "WINDOWS", "TRIMS", "EXTERIOR FINISHES", "LUMBER", "SHEATHING", "FLOOR FINISHES", "METAL AWNING"]
excluded_headings = ["PAINT", "WALL TILES", "FLOORING", "DOORS", "WINDOWS"] 
excluded_desc = ["Taping", "Mudding", "Screws", "INSULATION BAFFLES"]
add_headings = ["DRYWALL", "SHEATHING", "SIDING", "ROOFING", "INSULATION"]
headings_with_class = ["DRYWALL", "INSULATION", "SHEATHING", "SIDING"] 

# Add Class and sub class to Descriptions string
#db_df.loc[db_df["Class Desc"] == "GYPSUM"]["SKU Desc"] = db_df[db_df["Class Desc"] == "GYPSUM"]["Class Desc"]+' '+db_df[db_df["Class Desc"] == "GYPSUM"]["Sub Class Desc"]+' '+db_df[db_df["Class Desc"] == "GYPSUM"]["SKU Desc"]
# db_df["SKU Desc with class"] = db_df["Class Desc"]+' '+db_df["Sub Class Desc"]+' '+db_df["SKU Desc"]
db_df["SKU Desc with class"] = (
    db_df["Class Desc"].fillna('') + ' ' +
    db_df["Sub Class Desc"].fillna('') + ' ' +
    db_df["SKU Desc"].fillna('')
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

# For quick access
sku_desc_list = db_df["Norm_SKU_Desc"].tolist()

sku_desc_list_with_class = db_df["Norm_SKU_Desc with class"].tolist()

current_heading = None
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
    # print(f"desc:{desc}")

    # Skip processing for products under excluded headings
    if current_heading in excluded_headings:
        continue
    if desc in excluded_desc:
        continue

    if current_heading in headings_with_class:
        top_matches = find_top_matches(desc, sku_desc_list_with_class, db_df, topn=3)
    else:
        top_matches = find_top_matches(desc, sku_desc_list, db_df, topn=3)

    # For find_top_matches function
    # top_matches = find_top_matches(desc, sku_desc_list, db_df, topn=3)
    if top_matches:
        for rank, (db_idx, score) in enumerate(top_matches, start=1):
            # Assign results if score is good enough
            if score == 0: # Check to give '' for score 0
                input_df.at[idx, "Match_Score"] = round(score, 1)
                continue
            elif score < thresh:  # Raise flag for manual review needed when (0 < score < threshold)
                input_df.at[idx, "Review_Flag"] = 1
            
            if rank == 1:
                input_df.at[idx, "Matched_SKU_Nbr"] = db_df.at[db_idx, "SKU Nbr"]
                input_df.at[idx, "Matched_SKU_Desc"] = db_df.at[db_idx, "SKU Desc"]
                if current_heading in headings_with_class:
                    input_df.at[idx, "Matched_Norm_SKU_Desc"] = db_df.at[db_idx, "Norm_SKU_Desc with class"]
                else:
                    input_df.at[idx, "Matched_Norm_SKU_Desc"] = db_df.at[db_idx, "Norm_SKU_Desc"]
                input_df.at[idx, "Match_Score"] = round(score, 1)  # only for top-1
            elif rank == 2:
                input_df.at[idx, "Matched_SKU_Nbr-2"] = db_df.at[db_idx, "SKU Nbr"]
                input_df.at[idx, "Matched_SKU_Desc-2"] = db_df.at[db_idx, "SKU Desc"]
                input_df.at[idx, "Matched_Norm_SKU_Desc-2"] = db_df.at[db_idx, "Norm_SKU_Desc"]
            elif rank == 3:
                input_df.at[idx, "Matched_SKU_Nbr-3"] = db_df.at[db_idx, "SKU Nbr"]
                input_df.at[idx, "Matched_SKU_Desc-3"] = db_df.at[db_idx, "SKU Desc"]
                input_df.at[idx, "Matched_Norm_SKU_Desc-3"] = db_df.at[db_idx, "Norm_SKU_Desc"]

    # For find_best_match function
    #best_idx, score = find_best_match(desc, sku_desc_list, db_df)
    #if best_idx:
    #    if score == 0:  # Check to give '' for score 0
    #            input_df.at[idx, "Match_Score"] = round(score, 1)
    #        continue
    #    elif score < thresh:  # Raise flag for manual review needed when (0 < score < threshold)
    #        input_df.at[idx, "Review_Flag"] = 1
    #    input_df.at[idx, "Matched_SKU_Nbr"] = db_df.at[best_idx, "SKU Nbr"]
    #    input_df.at[idx, "Matched_SKU_Desc"] = db_df.at[best_idx, "SKU Desc"]
    #    input_df.at[idx, "Match_Score"] = round(score, 1)

# Save results back
output_file = "out/output-with-matches_4.xlsx"
# input_df.to_excel(output_file, index=False)
input_df[['DESCRIPTION','QTY WITH WASTAGE', 'UNIT', 'Matched_SKU_Desc', 'Matched_SKU_Nbr', 'Review_Flag']].to_excel(output_file, index=False)
print(f"Matching complete. Saved to {output_file}")

output_file = "out/output-with-matches_4.csv"
# input_df.to_csv(output_file, index=False)
input_df[['DESCRIPTION','QTY WITH WASTAGE', 'UNIT', 'Matched_SKU_Desc', 'Matched_SKU_Nbr', 'Review_Flag']].to_csv(output_file, index=False)
print(f"Matching complete. Saved to {output_file}")

output_file = "out/output-with-matches_5.csv"
input_df[['DESCRIPTION','Norm_Desc','Matched_Norm_SKU_Desc','Matched_SKU_Desc','Match_Score','Review_Flag']].to_csv(output_file, index=False)
print(f"Matching complete. Saved to {output_file}")

# Generate pdf
output_df = input_df[["QTY WITH WASTAGE", "DESCRIPTION", "UNIT", "Matched_SKU_Nbr", "Review_Flag"]]
output_df.loc["UNIT"] = output_df["UNIT"].fillna('EA')
output_df["Review_Flag"] = str(output_df["Review_Flag"])
output_df.loc[output_df["Review_Flag"] == '0'] = ''
output_df = output_df[output_df["DESCRIPTION"].notna()]

pdf = FPDF(orientation='L', format='Letter')
pdf.add_page()
pdf.set_font('Times', 'b', 15)
pdf.cell(200, 10, txt=f"{input_file}", ln=True, align="L")

# Create the table
pdf.ln(10)
pdf.set_font("Times", size=10)
h = 4
j = 0
pdf.cell(w=260, h=0.1, txt='', fill=True)
pdf.ln()
pdf.cell(w=20, h=h, txt='Line #', align='R')
pdf.cell(w=20, h=h, txt='Quantity', align='R')
pdf.cell(w=100, h=h, txt='Product Description')
pdf.cell(w=60, h=h, txt='Product Family')
pdf.cell(w=20, h=h, txt='UOP')
pdf.cell(w=40, h=h, txt='SKU')
pdf.ln()
pdf.cell(w=260, h=0.1, txt='', fill=True)
pdf.ln()
for i,data_row in output_df.iterrows():
    if i == 0:
        continue
    elif pd.isna(data_row.iloc[2]):
        pdf.ln()
        pdf.cell(w=20, h=h, txt='')
        pdf.cell(w=20, h=h, txt='')
        pdf.cell(w=100, h=h, txt=f'{data_row.iloc[1]}')
        pdf.cell(w=60, h=h, txt='')
        pdf.cell(w=20, h=h, txt='')
        pdf.cell(w=30, h=h, txt='')
        pdf.ln()
        pdf.cell(w=40, h=0.1, txt='')
        pdf.cell(w=160, h=0.1, txt='', fill=True)
        pdf.ln()
        continue
    
    pdf.cell(w=20, h=h, txt=f'{j}', align='R')
    pdf.cell(w=20, h=h, txt=f'{"" if pd.isna(data_row.iloc[0]) else int(data_row.iloc[0])}', align='R')
    pdf.cell(w=100, h=h, txt=f'{data_row.iloc[1]}')
    pdf.cell(w=60, h=h, txt='')
    pdf.cell(w=20, h=h, txt=f'{data_row.iloc[2]}')
    if data_row.iloc[4] == '1':
        pdf.set_font('Times', style="b")
    pdf.cell(w=30, h=h, txt=f'{data_row.iloc[3]}')
    pdf.set_font('Times', style="") 
    pdf.ln()
    j += 1
    
pdf.output("out/output_document.pdf")
