import re
from rapidfuzz import fuzz, process

def parse_description(desc: str):
    """
    Parse description into structured parts:
    - dimension: tuple(width, height)
    - length: length in feet (if found)
    - species: string
    - grade: string
    """
    desc = desc.upper().replace('"', ' IN ').replace('.', ' ')
    desc = desc.replace("'", " FT ")
    desc = re.sub(r'\bIN\.?\b', '', desc)
    desc = re.sub(r'(\d)[X×](\d)', r'\1 X \2', desc)
    desc = re.sub(r'\s+', ' ', desc)
    desc = re.sub(r"#\s+(\d)", r"#\1", desc)
    desc = re.sub(r'[^A-Z0-9\s#]', ' ', desc)  # clean junk

    tokens = desc.split()

    # --- Dimension ---
    dim = None
    dim_match = re.search(r'(\d+)\s*[X]\s*(\d+)', desc)
    if dim_match:
        dim = (int(dim_match.group(1)), int(dim_match.group(2)))

    # --- Length ---
    length = None
    len_match = re.search(r'(\d+)\s*(?:FT|\'|FEET)', desc)
    if len_match:
        length = int(len_match.group(1))

    # --- Grade ---
    grade = None
    grade_match = re.search(r'#\s*(\d+)', desc)
    if grade_match:
        grade = f"#{grade_match.group(1)}"

    species_keywords = ["SYP", "SPF", "DF", "FIR", "PINE", "CEDAR"]
    species = None
    for token in tokens:
        if token in species_keywords:
            species = token
            break

    return {
        "dimension": dim,
        "length": length,
        "species": species,
        "grade": grade,
        "raw": desc
    }

def structured_match(input_desc, candidates, topn=3):
    input_parsed = parse_description(input_desc)
    print(f"Input parsed: {input_parsed}")
    matches = []

    for cand in candidates:
        cand_parsed = parse_description(cand)
        print(cand_parsed)

        # Must match dimension + length
        if (input_parsed["dimension"] and cand_parsed["dimension"] and 
            input_parsed["dimension"] != cand_parsed["dimension"]):
            continue

        if (input_parsed["length"] and cand_parsed["length"] and 
            input_parsed["length"] != cand_parsed["length"]):
            continue

        # Score on species/grade + fuzzy text
        species_score = 20 if input_parsed["species"] and cand_parsed["species"] and input_parsed["species"] == cand_parsed["species"] else 0
        grade_score = 10 if input_parsed["grade"] and cand_parsed["grade"] and input_parsed["grade"] == cand_parsed["grade"] else 0
        fuzzy_score = fuzz.token_set_ratio(input_parsed["raw"], cand_parsed["raw"])

        total = species_score + grade_score + fuzzy_score
        matches.append((cand, total))

    return sorted(matches, key=lambda x: x[1], reverse=True)[:topn]

input_desc = "2x6 # 2 SYP - 8'"
candidates = [
    "2X4 128 5/8 SYP #2 FJ",
    "2X6 128 5/8 SYP #2 FJ",
    "2 IN. X 6 IN. X 8 FT. SYP #2 STANDAR",
    "2X12-22' #2 SYP"
]

print(structured_match(input_desc, candidates))
