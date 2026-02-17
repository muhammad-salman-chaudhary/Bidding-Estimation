import pandas as pd
import re
from rapidfuzz import process, fuzz
import math
from app.services.llm_openai import OpenAILLM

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
    desc = re.sub(r'([\s\d])?P.T\b', r'\1PRESSURE TREATED', desc)
    desc = re.sub(r'([\s\d])?ICE & WATER SHIELD\b', r'\1WEATHERSHIELD', desc)
    desc = re.sub(r'([\s\d])?STANDAR\b', r'\1', desc)
    desc = re.sub(r'([\s\d])?STANDA\b', r'\1', desc)
    desc = re.sub(r'([\s\d])?STAND\b', r'\1', desc)
    desc = re.sub(r'([\s\d])?SILL SEAL\b', r'\1SILL SEALER', desc)
    desc = re.sub(r'([\s\d])?LF/ROLL\b', r'\1FT/ROLL', desc)
    desc = re.sub(r'([\s\d])?LF/TUBE\b', r'\1FT/TUBE', desc)
    
    # A "TJI Joist", Trus Joist is a brand name for an I-joist
    desc = re.sub(r'([\s\d])?TJI\b', r'\1TJI I-JOIST', desc)
    desc = re.sub(r'([\s\d])?I-JOIS\b', r'\1I-JOIST', desc)
    desc = re.sub(r'([\s\d])?I-JOI\b', r'\1I-JOIST', desc)
    
    # Replace PLY with PLYWOOD
    # desc = re.sub(r'([\s\d])?SHEATHING PLY\b', r'\1SHEATHING PLYWOOD', desc)

    # Handle fractional inches in dimensions like 1-3/4"x11-1/4" -> keep as inches FIRST
    for match in re.findall(r"((\d+)-(\d+)/(\d+))\"", desc):
        if int(match[2]) != 0 and int(match[3]) != 0:
            # Check if this is part of a dimension (has X before or after)
            if re.search(r'[\d\s]*X\s*' + re.escape(match[0]) + r'\"|' + re.escape(match[0]) + r'\"\s*X\s*[\d\s]*', desc):
                # This is a dimension - convert to decimal inches
                total_inches = int(match[1]) + (int(match[2]) / int(match[3]))
                desc = re.sub(match[0] + '"', f'{total_inches} IN', desc)
    
    # Handle fractional inches in database format like 1-3/4 IN. -> keep as inches
    for match in re.findall(r"((\d+)-(\d+)/(\d+))\s+IN\.", desc):
        if int(match[2]) != 0 and int(match[3]) != 0:
            # This is a dimension in database format - convert to decimal inches
            total_inches = int(match[1]) + (int(match[2]) / int(match[3]))
            desc = re.sub(match[0] + r'\s+IN\.', f'{total_inches} IN', desc)
    
    # Handle fractional inches like 92-5/8" -> convert to feet (for lengths)
    for match in re.findall(r"((\d+)-(\d+)/(\d+))\"", desc):
        if int(match[2]) != 0 and int(match[3]) != 0:
            total_inches = int(match[1]) + (int(match[2]) / int(match[3]))
            feet = total_inches / 12
            desc = re.sub(match[0] + '"', f'{int(feet) if feet == int(feet) else round(feet, 2)} FT', desc)
    
    # Handle fractional inches like 92-5/8 (without quotes) -> convert to feet
    for match in re.findall(r"((\d+)-(\d+)/(\d+))", desc):
        if int(match[2]) != 0 and int(match[3]) != 0:
            # Only convert if this looks like a length (not part of dimensions)
            if not re.search(r'\d+\s*X\s*' + re.escape(match[0]), desc):
                total_inches = int(match[1]) + (int(match[2]) / int(match[3]))
                feet = total_inches / 12
                desc = re.sub(match[0], f'{int(feet) if feet == int(feet) else round(feet, 2)} FT', desc)
    
    # Replace mixed fractions with decimal equivalent (but not inches)
    for match in re.findall(r"((\d+)[\s-](\d+)/(\d+))", desc):
        if int(match[3]) != 0:
            # Skip if this is part of a fractional inch like "92-5/8\""
            if not re.search(r'\d+-' + re.escape(match[0]) + r'\"', desc):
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
            desc = re.sub(match[0], f'{float(match[1])} FT ', desc)
    
    if ("SYP" in desc) :
        matches = re.findall(r'((\d+\.?\d*)\s?(?:"|IN|IN\.|FT))', desc)
        if matches:
            match = matches[-1]
            if "FT" not in match[0]:
                feet = ( float(match[1]) /  12 )
                desc = re.sub(match[0], f'{int(feet) if feet == int(feet) else round( feet, 2 )} FT ', desc)
    
    # if ("SHEATHING" in desc) and not("PLYWOOD" in desc):
    #     desc = re.sub(r'([\s\d])?SHEATHING\b', r'\1SHEATHING PLYWOOD', desc)

    # Remove inches (IN, IN., ")
    desc = re.sub(r'(\d+)\s*IN(?![A-WYZ])\.?', r'\1 ', desc)
    desc = desc.replace('"', ' ')
    
    # Ensure spacing around X (When space may or may not exist on either side) (May be 2x2 or 2x2x2)
    #desc = re.sub(r'(\d)\s?[X×]\s?(\d)', r'\1 X \2', desc)
    # Modified to avoid matching wood type codes like HF, SYP, SPF, etc.
    matches = re.findall(r'(?=((\d+\.?\d*)\s?(?:FT)?\s?W?H?\s?[X×]\s?(\d+\.?\d*)\s?(FT)?\s?W?H?))', desc)
    for match in matches:
        # Check if this match contains wood type codes - if so, skip it
        wood_type_codes = ['HF', 'SYP', 'SPF', 'DF', 'DF-L', 'HEMLOCK', 'CEDAR', 'PINE', 'FIR', 'LARCH', 'GLULAM', 'MICROLAM', 'LVL']
        # Check both the full match and the original description for wood type codes
        if (any(wood_type in match[0] for wood_type in wood_type_codes) or 
            any(wood_type in desc for wood_type in wood_type_codes)):
            continue  # Skip this match to preserve wood type codes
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
    desc = re.sub(r'\s+', ' ', desc.strip())
    
    # print(desc)  
    return desc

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

    # --- R-value --- (moved outside INSULATION check to catch all R-values)
    # Try multiple R-value patterns
    r_patterns = [
        r'R(\d+\.?\d*)',  # R15, R13, etc.
        r'R-(\d+\.?\d*)', # R-15, R-13, etc.
    ]
    
    for pattern in r_patterns:
        r_match = re.search(pattern, desc, re.IGNORECASE)
        if r_match:
            r_value = f"R{r_match.group(1)}"
            r_value_span = r_match.span(1)
            break

    # --- Insulation Type --- (moved outside INSULATION check to catch all insulation types)
    insulation_map = {
        "ECOBATT": "ECOBATT",   
        "BATT": "BATT",
        "ROLL": "ROLL",
        "SPRAY FOAM": "SPRAY FOAM",
        "TYVEK": "TYVEK",
        "FOAMULAR": "FOAM",
        "EPS POLY": "FOAM",
        "ISO R-MATTE": "FOAM",
        "BLOWN": "BLOWN",
        "CELLULOSE": "BLOWN",
        "LOOSE FILL": "BLOWN",
        "ECOFILL": "BLOWN",
        "ATTICAT": "BLOWN"
    }

    desc_upper = desc.upper()
    insulation_type = None
    for k, v in insulation_map.items():
        if k in desc_upper:
            insulation_type = v
            break
    
    # Special cases for common patterns
    if not insulation_type:
        if "INSUL" in desc_upper and "BATT" in desc_upper:
            insulation_type = "BATT"
        elif "INSUL" in desc_upper and "ROLL" in desc_upper:
            insulation_type = "ROLL"
        elif "INSUL" in desc_upper and ("BLOWN" in desc_upper or "CELLULOSE" in desc_upper or "LOOSE" in desc_upper):
            insulation_type = "BLOWN"

    if ("INSULATION" in desc):
        pass  # Placeholder for insulation-specific logic

    # --- Dimension ---
    dim = None
    dim_spans = []
    # First try simple "2 x 4" form
    dim_match = re.search(r'(\d+\.?\d*)\s*[X]\s*(\d+\.?\d*)\b', desc, re.IGNORECASE)
    if dim_match:
        dim = (float(dim_match.group(1)), float(dim_match.group(2)))
        dim_spans = [dim_match.span(1), dim_match.group(2)]  # store positions
    
    # For insulation, also try to parse "16 O.C." as a dimension
    if ("INSULATION" in desc) and dim is None:
        oc_match = re.search(r'(\d+\.?\d*)\s*O\.?C\.?', desc, re.IGNORECASE)
        if oc_match:
            # For "16 O.C.", treat as a single dimension (spacing)
            dim = (float(oc_match.group(1)), float(oc_match.group(1)))
            dim_spans = [oc_match.span(1), oc_match.span(1)]

    # --- Length ---
    length = None
    length_span = None
    # Try multiple patterns for length parsing
    len_patterns = [
        r'(?<!X)\s(\d+\.?\d*)\s*(?:FT|\'|FEET)',  # Original pattern: " 12 FT" or " 12'"
        r'(?<!X)-(\d+\.?\d*)(?:\s|$)',  # New pattern: "-26" (after dimension)
        r'(?<!X)\s(\d+\.?\d*)(?:\s|$)(?!\s*(?:FT|\'|FEET))'  # Pattern for numbers not followed by FT/'
    ]
    
    for pattern in len_patterns:
        len_match = re.search(pattern, desc, re.IGNORECASE)
        if len_match:
            length = float(len_match.group(1))
            length_span = len_match.span(1)  # store position
            break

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
    wood_type_penalty = 0
    # Keyword boost
    keywords = ["LVL", "SYP", "SPF", "TYVEK", "WRAP", "TRIM", "CORNER", "POST", "LSU", "PRESSURE", "TREATED", "HF", "SP", "DRYWALL", "OSB", "HTT4","GUTTER","ASPHALT","WEATHERSHIELD","VALLEY","RIDGE CAP", "HARDIE", "BATT", "ROLL", "SPRAY FOAM", "I JOIST", "ADHESIVE", "SILL SEALER", "SOFFIT", "ANCHOR", "BOLT", "SIMPSON", "STRONG TIE", "HANGER", "HOLD-DOWN", "CONNECTOR", "NAIL", "SCREW", "HARDWARE"]
    keyword_score = sum(1 for k in keywords if k in input_desc and k in candidate_desc) * 30

    # Check for material type matches
    if "OSB" in input_desc and "OSB" not in candidate_desc:
        return 0

    # Product type matching - CRITICAL for accuracy
    # Define product type keywords that should not match across different categories
    product_type_keywords = {
        "BEAM": ["POWER BEAM", "ANTHONY POWER BEAM", "LVL", "GLULAM", "MICROLAM", "I-JOIST", "TJI"],
        "DECKING": ["TREX", "COMPOSITE", "DECK", "FASCIA", "BOARD", "PLANK"],
        "LUMBER": ["SYP", "SPF", "DF", "DF-L", "HEMLOCK", "CEDAR", "PINE", "FIR", "LARCH", "HF"],
        "HARDWARE": ["ANCHOR", "BOLT", "HANGER", "CONNECTOR", "SIMPSON", "STRONG TIE", "TIE", "HARDWARE", "NAIL", "SCREW", "HOLD-DOWN"],
        "TRUSS": ["TRUSS", "FLOOR TRUSS", "ROOF TRUSS", "WOOD TRUSS"]
    }
    
    # Check for product type mismatches
    input_product_types = []
    candidate_product_types = []
    
    for product_type, keywords in product_type_keywords.items():
        if any(kw in input_desc.upper() for kw in keywords):
            input_product_types.append(product_type)
        if any(kw in candidate_desc.upper() for kw in keywords):
            candidate_product_types.append(product_type)
    
    # Reject if product types don't match
    if input_product_types and candidate_product_types:
        if not any(pt in candidate_product_types for pt in input_product_types):
            return 0  # REJECT completely if product types don't match
    elif input_product_types and not candidate_product_types:
        # If input has specific product type but candidate doesn't, reject
        return 0  # REJECT: Input has specific product type but candidate is generic
    
    # Pressure treatment matching - CRITICAL for accuracy
    input_pt_keywords = ["P.T.", "PRESSURE TREATED", "PT"]
    candidate_pt_keywords = ["P.T.", "PRESSURE TREATED", "PT"]
    
    input_is_pt = any(kw in input_desc.upper() for kw in input_pt_keywords)
    candidate_is_pt = any(kw in candidate_desc.upper() for kw in candidate_pt_keywords)
    
    # STRICT pressure treatment matching - reject if pressure treatment doesn't match
    if input_is_pt and not candidate_is_pt:
        return 0  # REJECT: Input is pressure treated but candidate is not
    elif not input_is_pt and candidate_is_pt:
        return 0  # REJECT: Input is not pressure treated but candidate is

    # Wood type matching - CRITICAL for accuracy
    wood_types = ["SYP", "SPF", "DF", "DF-L", "HEMLOCK", "CEDAR", "PINE", "FIR", "LARCH", "GLULAM", "MICROLAM", "LVL", "HF"]
    input_wood_types = [wt for wt in wood_types if wt in input_desc.upper()]
    candidate_wood_types = [wt for wt in wood_types if wt in candidate_desc.upper()]
    
    # STRICT wood type matching - reject if wood types don't match exactly
    if input_wood_types and candidate_wood_types:
        # Check if any input wood type matches any candidate wood type
        wood_type_match = any(wt in candidate_desc.upper() for wt in input_wood_types)
        if not wood_type_match:
            return 0  # REJECT completely if wood types don't match
    elif input_wood_types and not candidate_wood_types:
        # If input has wood type but candidate doesn't, apply heavy penalty
        wood_type_penalty = -200
    elif not input_wood_types and candidate_wood_types:
        # If candidate has wood type but input doesn't, apply medium penalty
        wood_type_penalty = -100
    else:
        wood_type_penalty = 0

    input_parsed = parse_description(input_desc)
    candidate_parsed = parse_description(candidate_desc)
    # Check for drywall products (both "DRYWALL" and "GYPSUM BOARD" are drywall)
    input_is_drywall = "DRYWALL" in input_desc or "GYPSUM BOARD" in input_desc
    candidate_is_drywall = "DRYWALL" in candidate_desc or "GYPSUM BOARD" in candidate_desc
    
    if input_is_drywall and candidate_is_drywall and input_parsed["dimension"] and candidate_parsed["dimension"] and input_parsed["length"] and candidate_parsed["length"]:
        input_dims = ( input_parsed["dimension"][0], input_parsed["dimension"][1], input_parsed["length"] )
        candidate_dims = ( candidate_parsed["dimension"][0], candidate_parsed["dimension"][1], candidate_parsed["length"] )
        if sorted(input_dims) != sorted(candidate_dims):
            return 0
    elif ("INSULATION" in input_desc):
        r_value_score=0
        if not("INSULATION" in candidate_desc) and not("INSUL" in candidate_desc):
            return 0
        
        # R-value matching - STRICT matching for insulation
        if input_parsed["r_value"] and candidate_parsed["r_value"]:
            input_r = int(input_parsed["r_value"][1:])  # Extract number from "R15"
            candidate_r = int(candidate_parsed["r_value"][1:])
            
            if (input_r is not None) and (candidate_r is not None):
            # Exact match gets highest score
                if input_r == candidate_r:
                    r_value_score = 100
                else:
                    # For very different R-values, return 0 to reject the match
                    return 0
        elif input_parsed["r_value"] and not candidate_parsed["r_value"]:
            # Input has R-value but candidate doesn't - allow with low score
            r_value_score = 10
        elif not input_parsed["r_value"] and candidate_parsed["r_value"]:
            # Candidate has R-value but input doesn't - allow with low score
            r_value_score = 10
        else:
            # Neither has R-value - neutral
            r_value_score = 50
        
        # Insulation type matching
        if input_parsed["insulation_type"] and candidate_parsed["insulation_type"]:
            if input_parsed["insulation_type"] == candidate_parsed["insulation_type"]:
                insulation_type_score = 100
            else:
                # Different types but both are insulation - partial score
                insulation_type_score = 30
        elif input_parsed["insulation_type"] and not candidate_parsed["insulation_type"]:
            # Input has specific type but candidate doesn't - partial score
            insulation_type_score = 50
        elif not input_parsed["insulation_type"] and candidate_parsed["insulation_type"]:
            # Candidate has specific type but input doesn't - partial score
            insulation_type_score = 50
        else:
            # Neither has specific type - neutral
            insulation_type_score = 50
        
        # Dimension matching
        insulation_dim_score = 0
        if not(input_parsed["dimension"] is None) and not(candidate_parsed["dimension"] is None):
            if (input_parsed["dimension"][0] in candidate_parsed["dimension"]) or (input_parsed["dimension"][1] in candidate_parsed["dimension"]):
                insulation_dim_score = 300
        elif (input_parsed["thickness"] is not None) and (candidate_parsed["dimension"] is not None):
            if (candidate_parsed["dimension"] is not None) and (input_parsed["thickness"] in candidate_parsed["dimension"]):
                insulation_dim_score = 300
            elif (input_parsed["thickness"] in (round(candidate_parsed["dimension"][0]), round(candidate_parsed["dimension"][1]))):
                insulation_dim_score = 200
            elif (input_parsed["thickness"] in (round(candidate_parsed["dimension"][0])+1, round(candidate_parsed["dimension"][1])+1)):
                insulation_dim_score = 100
        elif not(input_parsed["dimension"] is None) and (candidate_parsed["dimension"] is None):
            # Input has dimension but candidate doesn't - partial score
            insulation_dim_score = 50
        elif (input_parsed["dimension"] is None) and not(candidate_parsed["dimension"] is None):
            # Candidate has dimension but input doesn't - partial score
            insulation_dim_score = 50
        else:
            # Neither has dimension - neutral
            insulation_dim_score = 50
            
        insulation_score = r_value_score + insulation_dim_score + insulation_type_score
    else:
        # --- Dimension + Hardie + Sill Sealer fallback ---
        if ("HARDIE" in input_desc) or (("SEAL" in input_desc) and ("SILL" in input_desc)):
            if ("SEAL" in input_desc) and ("SILL" in input_desc):
                # Special logic for sill sealer products
                input_thickness = input_parsed["thickness"]
                candidate_thickness = candidate_parsed["thickness"]
                input_dim = input_parsed["dimension"]
                candidate_dim = candidate_parsed["dimension"]
                
                # Check if sizes match using flexible sill sealer logic
                sizes_match = False

                if not("SEAL" in candidate_desc) and ("SILL" in candidate_desc):
                    return 0

                # 1. Thickness matches exactly
                if input_thickness and candidate_thickness and input_thickness == candidate_thickness:
                    sizes_match = True
                
                # 2. Input thickness is in candidate's dimension
                elif input_thickness and candidate_dim and input_thickness in candidate_dim:
                    sizes_match = True
                
                # 3. Candidate thickness is in input's dimension  
                elif candidate_thickness and input_dim and candidate_thickness in input_dim:
                    sizes_match = True
                
                # 4. Dimensions match (for cases where both are described as dimensions)
                elif input_dim and candidate_dim and input_dim == candidate_dim:
                    sizes_match = True
                
                # If none of the above match, reject
                if not sizes_match:
                    return 0
            else:
                # Regular Hardie logic
                if input_parsed["dimension"] and candidate_parsed["dimension"]:
                    if input_parsed["dimension"] != candidate_parsed["dimension"]:
                        # retry with rounded dims
                        inp_dim_rounded = tuple(round_nearest_half_or_int(v) for v in input_parsed["dimension"])
                        cand_dim_rounded = tuple(round_nearest_half_or_int(v) for v in candidate_parsed["dimension"])
                        if inp_dim_rounded != cand_dim_rounded:
                            return 0
        else:
            if (input_parsed["dimension"] != candidate_parsed["dimension"]) and (not (input_parsed["dimension"] is None)) and (not (candidate_parsed["dimension"] is None)):
                return 0
            
        # if "SYP" in input_desc: #2 X 12 #2 SYP 20 FT, 2 X 4 #2 SYP 8.72 FT
        #     print(input_desc,input_parsed['dimension'],input_parsed['length'],">>>",candidate_desc,candidate_parsed['dimension'],candidate_parsed['length'], ">>>", fuzzy_score, keyword_score)
            
        if (input_parsed["length"] != candidate_parsed["length"]) and (not (input_parsed["length"] is None)) and (not (candidate_parsed["length"] is None)):
            return 0
        # Skip thickness matching for sill sealer products (handled in special case above)
        if not (("SEAL" in input_desc) and ("SILL" in input_desc)):
            if ("SHEATHING" in input_desc) and input_parsed["thickness"] is not None and candidate_parsed["thickness"] is not None:
                thickness_difference = abs(input_parsed["thickness"] - candidate_parsed["thickness"])
                if thickness_difference > 0.5:
                    return 0
            elif (input_parsed["thickness"] != candidate_parsed["thickness"]) and (not (input_parsed["thickness"] is None)) and (not (candidate_parsed["thickness"] is None)):
                return 0
        
    grade_score = 10 if input_parsed["grade"] and candidate_parsed["grade"] and input_parsed["grade"] == candidate_parsed["grade"] else 0
    
    # Penalty for hardware products without keyword overlap
    hardware_penalty = 0
    if input_product_types and "HARDWARE" in input_product_types:
        if keyword_score == 0:  # No common keywords
            hardware_penalty = -20  # Light penalty for hardware matches without keyword overlap
    
    # Boost for hardware products with partial name matches
    hardware_boost = 0
    if input_product_types and "HARDWARE" in input_product_types:
        # Check for partial name matches (e.g., "LUS210" in "LUS210 2X10...")
        input_words = input_desc.split()
        candidate_words = candidate_desc.split()
        
        # Look for exact word matches - only match product codes (letters + numbers)
        for input_word in input_words:
            if len(input_word) >= 3 and any(c.isalpha() for c in input_word):  # Only consider words with letters
                for candidate_word in candidate_words:
                    if len(candidate_word) >= 3 and any(c.isalpha() for c in candidate_word):  # Only consider words with letters
                        # Check for exact match, prefix match, or fuzzy match for product codes
                        if (input_word == candidate_word or
                            input_word.startswith(candidate_word) or candidate_word.startswith(input_word) or
                            (len(input_word) >= 4 and len(candidate_word) >= 4 and 
                             fuzz.ratio(input_word, candidate_word) >= 80)):  # Fuzzy match for similar product codes
                            hardware_boost += 50  # Strong boost for partial name matches
                            break
        
        # Special boost for MST products (MST12 should match MSTI48)
        if "MST" in input_desc and "MST" in candidate_desc:
            hardware_boost += 30  # Additional boost for MST products
    
    # Weighted total
    # return fuzzy_score * 0.5 + keyword_score * 0.3 + dimension_score * 0.2
    
    # For insulation products, prioritize insulation-specific scoring over fuzzy matching
    if ("INSULATION" in input_desc):
        # For insulation, use insulation_score as the primary score with minimal fuzzy influence
        return insulation_score + (fuzzy_score * 0.1) + keyword_score + grade_score + wood_type_penalty + hardware_penalty + hardware_boost
    else:
        # For non-insulation products, use the original scoring
        return fuzzy_score + keyword_score + grade_score + insulation_score + wood_type_penalty + hardware_penalty + hardware_boost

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

def get_category_mapping():
    """Map input headings to relevant database Class Desc and Sub Class Desc."""
    return {
        "CONNECTIONS": {
            "class_descriptions": ["METAL PRODUCTS"],
            "sub_class_descriptions": [
                "ANCHORING SYSTEMS", "ANGLES, CLIPS & STRAPS", "CONNECTOR NAILS & SCREWS", 
                "DECK & FENCE", "DECORATIVE HARDWARE", "JOIST HANGERS", "OTHER", "POST CAPS & BASES"
            ]
        },
        "LUMBER": {
            "class_descriptions": ["DIMENSIONAL LUMBER", "PRESSURE TREATED/DECKING", "ENGINEERED WOOD PRODUCTS"],
            "sub_class_descriptions": [
                "2X3 STUDS", "8FT STUDS", "9FT-10FT STUDS", "CEDAR", "COMPOSITE DECK/RAIL", 
                "LVL (LAMINATED VENEER)", "NARROW", "PT BOARDS", "PT DECK BOARDS", 
                "PT DIMENSIONAL LUMBER", "PT PLYWOOD", "PT TIMBERS", "S/O FRAMING PACKAGES", 
                "SHORT LUMBER", "TIMBERS", "WIDE"
            ]
        },
        "FRAMING": {
            "class_descriptions": ["DIMENSIONAL LUMBER", "PRESSURE TREATED/DECKING", "ENGINEERED WOOD PRODUCTS"],
            "sub_class_descriptions": [
                "2X3 STUDS", "8FT STUDS", "9FT-10FT STUDS", "CEDAR", "COMPOSITE DECK/RAIL", 
                "LVL (LAMINATED VENEER)", "NARROW", "PT BOARDS", "PT DECK BOARDS", 
                "PT DIMENSIONAL LUMBER", "PT PLYWOOD", "PT TIMBERS", "S/O FRAMING PACKAGES", 
                "SHORT LUMBER", "TIMBERS", "WIDE"
            ]
        },
        "DRYWALL": {
            "class_descriptions": ["GYPSUM"],
            "sub_class_descriptions": [
                "BACKER BOARD", "BACKERBOARD", "BOARD", "CORNERBEAD/TRIM", "EXTERIOR SHEATHING", 
                "INDUSTRIAL MOVING", "JOINT TREATMENT", "METAL STUDS/LATHE", "TAPE/ABRASIVES", "TOOLS"
            ]
        },
        "INSULATION": {
            "class_descriptions": ["INSULATION"],
            "sub_class_descriptions": [
                "FIBERGLASS BATTS", "FIBERGLASS ROLLS", "HOUSEWRAP", "INSULATION ACCESSORIES", 
                "LOOSE FILL INSULATION", "MINERAL WOOL", "SHEATHINGS", "SPRAY FOAM"
            ]
        },
        "SIDING": {
            "class_descriptions": ["SIDING"],
            "sub_class_descriptions": [
                "FIBER CEMENT", "HARDBOARD", "PLYWOOD", "SOLID WOOD", "TRIMCOIL", "VINYL", "WAFERBOARD"
            ]
        },
        "ROOFING": {
            "class_descriptions": ["ROOFING", "EXTERIOR ROOFING PROJECT"],
            "sub_class_descriptions": [
                "FLASHING", "GUTTER ACCESSORIES", "LEAK BARRIERS", "METAL GUTTER", "METAL ROOFING", 
                "MINERAL SURFACE ROLLS", "PLASTIC ROOFING", "ROOF CEMENTS", "ROOF COATINGS", 
                "ROOF MEMBRANES", "SHINGLES", "UNDERLAYMENT", "VENTILATION", "VINYL GUTTER"
            ]
        },
        "SHEATHING": {
            "class_descriptions": ["PLYWOOD", "BOARDS", "INSULATION"],
            "sub_class_descriptions": [
                "CEDAR", "COMPOSITION", "FURRING", "HARDWOOD", "MELAMINE", "OSB", "PATTERN STOCK", 
                "PRIMED PVC", "PROJECT PANELS", "SANDED", "SHEATHING", "SPECIALTY", "TRIM BOARDS", 
                "WHITEWOOD", "WHITEWOOD SELECT", "INSULATION ACCESSORIES"
            ]
        },
        "FLOOR FINISHES": {
            "class_descriptions": ["ENGINEERED WOOD PRODUCTS"],
            "sub_class_descriptions": ["LVL (LAMINATED VENEER)"]
        },
        "EXTERIOR FINISHES": {
            "class_descriptions": ["SIDING", "ROOFING"],
            "sub_class_descriptions": [
                "FIBER CEMENT", "FLASHING", "HARDBOARD", "LEAK BARRIERS", "MINERAL SURFACE ROLLS", 
                "PLYWOOD", "ROOF CEMENTS", "ROOF COATINGS", "ROOF MEMBRANES", "SHINGLES", 
                "SOLID WOOD", "TRIMCOIL", "UNDERLAYMENT", "VENTILATION", "VINYL", "WAFERBOARD"
            ]
        },
        "METAL AWNING": {
            "class_descriptions": ["METAL PRODUCTS", "EXTERIOR ROOFING PROJECT"],
            "sub_class_descriptions": [
                "ANCHORING SYSTEMS", "ANGLES, CLIPS & STRAPS", "CONNECTOR NAILS & SCREWS", 
                "DECK & FENCE", "DECORATIVE HARDWARE", "FLASHING", "GUTTER ACCESSORIES", 
                "JOIST HANGERS", "METAL GUTTER", "METAL ROOFING", "OTHER", "PLASTIC ROOFING", 
                "POST CAPS & BASES", "VINYL GUTTER"
            ]
        }
    }

def filter_by_category(db_df, category_mapping):
    """Filter database DataFrame based on category mapping."""
    if not category_mapping:
        return db_df
    
    class_mask = db_df["Class Desc"].isin(category_mapping["class_descriptions"])
    sub_class_mask = db_df["Sub Class Desc"].isin(category_mapping["sub_class_descriptions"])
    
    return db_df[class_mask | sub_class_mask]

def find_top_matches(desc, sku_list, db_df, topn=3, category_mapping=None, original_db_df=None):
    """Return top N matches with hybrid scoring, optionally filtered by category."""
    # Filter database by category if mapping provided
    if category_mapping:
        filtered_db_df = filter_by_category(db_df, category_mapping)
        if filtered_db_df.empty:
            return []  # No matches in this category
        # Use filtered database for matching
        filtered_sku_list = filtered_db_df["Norm_SKU_Desc"].tolist()
        fuzzy_matches = process.extract(desc, filtered_sku_list, scorer=fuzz.token_sort_ratio, limit=25)
        # s = llm.llm_similarity_scores(desc, sku_list)  
        # print(fuzzy_matches, s)
        scored_matches = []
        for candidate, _, db_idx in fuzzy_matches:
            # Get the actual row from filtered database
            filtered_row = filtered_db_df.iloc[db_idx]
            # Get the original index in the full database
            original_idx = filtered_row.name
            cand_desc = filtered_sku_list[db_idx]
            score = hybrid_score(desc, cand_desc)
            # If we have an original database, ensure the index exists there
            if original_db_df is not None:
                if original_idx in original_db_df.index:
                    scored_matches.append((original_idx, score))
                else:
                    # Fallback: use the filtered database index
                    scored_matches.append((db_idx, score))
            else:
                scored_matches.append((original_idx, score))
    else:
        # Use full database
        fuzzy_matches = process.extract(desc, sku_list, scorer=fuzz.token_sort_ratio, limit=25)
        
        scored_matches = []
        for candidate, _, db_idx in fuzzy_matches:
            cand_desc = sku_list[db_idx]
            score = hybrid_score(desc, cand_desc)
            scored_matches.append((db_idx, score))

    # Sort by hybrid score
    scored_matches.sort(key=lambda x: x[1], reverse=True)
    
    # Return top N
    return scored_matches[:topn]

def find_perfect_match_enhanced(desc, db_df, current_heading, llm=None, category_mapping=None):
    """
    Enhanced matching function specifically for non-framing/lumber categories.
    Uses LLM to find the perfect match from top candidates.
    """
    if llm is None:
        llm = OpenAILLM()
    
    # Categories that need enhanced matching
    enhanced_categories = ["ROOFING", "SHEATHING", "DRYWALL", "INSULATION", "SIDING", "TRIMS", "EXTERIOR FINISHES", "FLOOR FINISHES", "METAL AWNING", "WALL TILE", "CONNECTIONS"]
    
    if current_heading not in enhanced_categories:
        return None
    
    # Special case for sill sealer products - use original hybrid scoring instead of LLM
    if ("SEAL" in desc) and ("SILL" in desc):
        # Use the original hybrid scoring logic for sill sealer products
        sku_list = db_df["Norm_SKU_Desc"].tolist()
        best_idx, best_score = find_best_match(desc, sku_list, db_df)
        if best_idx is not None and best_score > 0:
            return {
                'db_idx': best_idx,
                'score': best_score,
                'reasoning': f'Hybrid scoring match for sill sealer (score: {best_score})'
            }
        return None
    
    # Create SKU Desc with class column if it doesn't exist
    if "SKU Desc with class" not in db_df.columns:
        db_df["SKU Desc with class"] = (
            db_df["Class Desc"].fillna('') + ' ' +
            db_df["Sub Class Desc"].fillna('') + ' ' +
            db_df["SKU Desc"].fillna('')
        )
    
    # Filter database by category if mapping provided
    if category_mapping:
        filtered_db_df = filter_by_category(db_df, category_mapping)
        if filtered_db_df.empty:
            return None  # No matches in this category
        # Use filtered database for matching
        working_db_df = filtered_db_df
    else:
        working_db_df = db_df
    
    # Get all SKU descriptions for the current heading category
    if current_heading in ["DRYWALL", "INSULATION", "SHEATHING"]:
        # Use descriptions with class information
        sku_descriptions = working_db_df["SKU Desc with class"].fillna('').tolist()
    else:
        # Use regular descriptions
        sku_descriptions = working_db_df["SKU Desc"].fillna('').tolist()
    
    # Get top 30 fuzzy matches as candidates
    fuzzy_matches = process.extract(desc, sku_descriptions, scorer=fuzz.token_sort_ratio, limit=30)
    
    if not fuzzy_matches:
        return None
    
    # Extract candidate descriptions
    candidates = [match[0] for match in fuzzy_matches]
    
    # Use LLM to find perfect match
    perfect_match_result = llm.llm_find_perfect_match(desc, candidates)
    
    if perfect_match_result.has_match and perfect_match_result.perfect_match:
        # Find the index of the matched SKU in the database
        matched_sku = perfect_match_result.perfect_match.matched_sku
        confidence = perfect_match_result.perfect_match.confidence
        
        # Find the database index for this match
        for idx, sku_desc in enumerate(sku_descriptions):
            if sku_desc == matched_sku:
                # Get the original index from the working database
                original_idx = working_db_df.index[idx]
                return {
                    'db_idx': original_idx,
                    'score': confidence * 100,  # Convert to 0-100 scale
                    'reasoning': perfect_match_result.perfect_match.reasoning
                }
    
    return None
