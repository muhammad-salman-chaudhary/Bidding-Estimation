import pandas as pd
from fpdf import FPDF 

from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.styles import PatternFill, Font, Alignment, Border
from openpyxl.utils import get_column_letter
# from openpyxl.worksheet.cell_range import CellRange

# Generate pdf
def add_header_pdf(pdf, h):
    pdf.set_font("Times", 'B', size=10)
    pdf.ln()
    pdf.cell(w=260, h=0.3, txt='', fill=True)
    pdf.ln(2)
    pdf.cell(w=20, h=h, txt='Line #', align='R')
    pdf.cell(w=20, h=h, txt='Quantity', align='R')
    pdf.cell(w=110, h=h, txt='Product Description')
    pdf.cell(w=50, h=h, txt='Product Family')
    pdf.cell(w=20, h=h, txt='UOP')
    pdf.cell(w=40, h=h, txt='SKU')
    pdf.ln(h+2)
    pdf.cell(w=260, h=0.3, txt='', fill=True)
    pdf.ln(h)
    return pdf
    
def generate_pdf(input_df, out_filepath):
    output_df = input_df[["QTY WITH WASTAGE", "DESCRIPTION", "UNIT", "Matched_SKU_Nbr", "Review_Flag","Product_Family"]]
    output_df["Review_Flag"] = output_df["Review_Flag"].astype(str)
    output_df.loc[output_df["Review_Flag"] == '0', "Review_Flag"] = ''
    output_df = output_df[output_df["DESCRIPTION"].notna()]
    output_df["Product_Family"] = output_df["Product_Family"]

    pdf = FPDF(orientation='L', format='Letter')
    pdf.add_page()
    pdf.set_font('Times', 'B', 15)
    pdf.cell(w=200, h=8, txt='Estimate of Materials', ln=True, align="L")
    pdf.ln(2)

    # Create the table
    h = 4
    j = 0
    pdf = add_header_pdf(pdf, h)
    pdf.set_font("Times", '', size=10)

    # headings under which SKU should be hidden
    skip_sku_headings = ["FLOORING", "WALL TILES", "PAINT", "DOORS", "WINDOWS", "HARDWARE", "FLOOR FINISHES", "HARDWARES", "WALL TILE"]
    skip_sku = False   # flag to control printing SKU

    for i, data_row in output_df.iterrows():
        
        # Adding page Header
        if (pdf.y + h > pdf.page_break_trigger):
            pdf.add_page()
            pdf = add_header_pdf(pdf, h)
            pdf.set_font("Times", '', size=10)
        
        desc = str(data_row["DESCRIPTION"]).strip()
        qty = data_row["QTY WITH WASTAGE"]
        sku = data_row["Matched_SKU_Nbr"]
        unit = data_row["UNIT"]
        family = data_row["Product_Family"]

        # --- Heading rows: no qty and no sku ---
        if (pd.isna(qty) or str(qty).strip() == "") and (pd.isna(sku) or str(sku).strip() == ""):
            # Taking last Heading to next page and Adding new page Header
            if (pdf.y + 2*h + 2  > pdf.page_break_trigger):
                pdf.add_page()
                pdf = add_header_pdf(pdf, h)
            pdf.set_font('Times', 'B', 11)  
            pdf.ln(2)
            pdf.cell(w=20, h=h, txt='')      
            pdf.cell(w=20, h=h, txt='')      
            pdf.cell(w=110, h=h, txt=desc)   
            pdf.cell(w=50, h=h, txt='')
            pdf.cell(w=20, h=h, txt='')
            pdf.cell(w=40, h=h, txt='')      
            pdf.set_font('Times', '', 10)    
            pdf.ln()
            pdf.cell(w=40, h=0.2, txt='')
            pdf.cell(w=160, h=0.2, txt='', fill=True)
            pdf.ln()

            # update flag if this heading should skip SKU
            if desc.upper() in skip_sku_headings:
                skip_sku = True
            else:
                skip_sku = False
            continue

        # --- Normal product rows ---
        if pd.isna(unit) or str(unit).strip() == "":
            unit = "EA"
        
        pdf.cell(w=20, h=h, txt=f'{j}', align='R')
        pdf.cell(w=20, h=h, txt=f'{"" if pd.isna(qty) else int(qty)}', align='R')
        pdf.cell(w=110, h=h, txt=desc)
        pdf.cell(w=50, h=h, txt=family)
        pdf.cell(w=20, h=h, txt=unit)

        # SKU cell
        if skip_sku:
            pdf.cell(w=40, h=h, txt='')   # leave SKU blank
        else:
            if pd.isna(sku) or str(sku).strip() == "":
                pdf.set_text_color(255, 0, 0)  # red
                pdf.cell(w=40, h=h, txt="Item not found")
                pdf.set_text_color(0, 0, 0)    # reset back
            else:
                if data_row["Review_Flag"] == '1':
                    pdf.set_font('Times', style="B")
                pdf.cell(w=40, h=h, txt=f'{sku}')
                pdf.set_font('Times', style="") 

        pdf.ln()
        j += 1
        
    pdf.output(out_filepath)
    
def generate_excel(input_df, out_filepath):
    output_df = input_df[["DESCRIPTION", "QTY WITH WASTAGE", "UNIT", "Matched_SKU_Nbr", "Matched_SKU_Desc", "Review_Flag","Product_Family"]]
    output_df.to_excel(out_filepath, index=False)

def generate_worksheet(workbook, start_row, input_df, output_df, excel_filepath):
    sheet = workbook["OVERALL SUMMARY"]

    # Add new columns to the input sheet
    new_columns = ["Matched_SKU_Desc", "Matched_SKU_Nbr", "Product_Family"]

    # Verify that the new columns exist in output_df
    missing_columns = [col for col in new_columns if col not in output_df.columns]
    if missing_columns:
        raise ValueError(f"Missing columns in output_df: {missing_columns}")

    num_columns = len(input_df.columns)

    # Copy header style from the first header cell (e.g., DESCRIPTION)
    header_cell = sheet.cell(row=1, column=1)  # First header cell
    header_style = {
        'fill': header_cell.fill if header_cell.fill else PatternFill(),
        'font': header_cell.font if header_cell.font else Font(),
        'alignment': header_cell.alignment if header_cell.alignment else Alignment(),
        'border': header_cell.border if header_cell.border else Border()
    }

    # Add new columns to the input sheet with copied header style
    for col_idx, col_name in enumerate(new_columns, start=num_columns + 1):
        cell = sheet.cell(row=1, column=col_idx)
        cell.value = col_name
        # Apply header style
        cell.fill = PatternFill(
            fill_type=header_style['fill'].fill_type,
            start_color=header_style['fill'].start_color,
            end_color=header_style['fill'].end_color
        )
        cell.font = Font(
            name=header_style['font'].name,
            size=header_style['font'].size,
            bold=header_style['font'].bold,
            italic=header_style['font'].italic,
            color=header_style['font'].color
        )
        cell.alignment = Alignment(
            horizontal=header_style['alignment'].horizontal,
            vertical=header_style['alignment'].vertical
        )
        cell.border = Border(
            left=header_style['border'].left,
            right=header_style['border'].right,
            top=header_style['border'].top,
            bottom=header_style['border'].bottom
        )

    # Append data from output_df to the new columns
    for row_idx, row_data in enumerate(dataframe_to_rows(output_df[new_columns], index=False, header=False), start=start_row + 2):
        for col_idx, value in enumerate(row_data, start=num_columns + 1):
            sheet.cell(row=row_idx, column=col_idx).value = value
            sheet.cell(row=row_idx, column=col_idx).font = Font(name="Calibri", size=12)

    # Auto-adjust column widths for new columns only
    total_columns = num_columns + len(new_columns)
    for col_idx in range(num_columns + 1, total_columns + 1):
        column_letter = get_column_letter(col_idx)
        max_length = 0
        for row in sheet[column_letter]:
            try:
                if row.value:
                    # Estimate width based on text length (adjust multiplier as needed)
                    max_length = max(max_length, len(str(row.value)))
            except:
                pass
        # Set column width (multiplier 1.2 for padding, adjust as needed)
        adjusted_width = max_length * 1.2
        # Ensure a minimum width for readability
        sheet.column_dimensions[column_letter].width = max(adjusted_width, 10)
        # Ensure the column is not hidden
        sheet.column_dimensions[column_letter].hidden = False

    # Save the modified workbook with formatting preserved
    workbook.save(excel_filepath)

