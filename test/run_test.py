import pandas as pd
import sys
sys.path.append('../backend')
from app.services.generate import filter_match_SKU, generate_pdf, generate_excel

# Load files
db_file = 'docs/D21 D22 Assortments ATL DFW (2).xlsx'
input_file = 'docs/Takeoff - 510 Dice Street, Lot 5 Block 2, G.T. Sullivans Addition (1).xlsx'
#input_file = 'docs/Takeoff - Adkins House.xlsx'
#input_file = 'docs/Takeoff - (Lot 1) Delia Drive Wauconda.xlsx'


input_df = pd.read_excel(input_file, sheet_name="OVERALL SUMMARY")
db_df = pd.read_excel(db_file)

output_df = filter_match_SKU(input_df, db_df)
generate_pdf(output_df, "out/output_document.pdf")

# Save results back
#output_file = "out/output-with-matches_4.xlsx"
#input_df.to_excel(output_file, index=False)
#print(f"Matching complete. Saved to {output_file}")

output_file = "out/output-with-matches.csv"
input_df.to_csv(output_file, index=False)
print(f"Matching complete. Saved to {output_file}")

output_file = "out/output-with-matches_short.csv"
input_df[['DESCRIPTION','Norm_Desc','Matched_Norm_SKU_Desc','Matched_SKU_Desc','Match_Score','Review_Flag']].to_csv(output_file, index=False)
print(f"Matching complete. Saved to {output_file}")

