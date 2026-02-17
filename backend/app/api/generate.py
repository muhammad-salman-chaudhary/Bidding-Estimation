# from typing import Annotated, List
from fastapi import APIRouter, File, UploadFile
from fastapi.responses import StreamingResponse, FileResponse # For sending the file back
from typing import AsyncGenerator, Any

import base64
from io import BytesIO
import pandas as pd
import openpyxl

from app.models import APIResponse, SKUStreamEventType
from app.services.match_sku import matchSKU
from app.services.generate import generate_pdf, generate_worksheet #, generate_excel

db_file = 'docs/D21 D22 Assortments ATL DFW (2).xlsx'
db_df = pd.read_excel(db_file)

generator_router = APIRouter()

@generator_router.post("/generate")
async def match_generate_pdf( 
    document: UploadFile = File(...)
    ):
    
    out_filedir = 'out'
    out_filename = "output_document.pdf"
    out_filepath = f'{out_filedir}/{out_filename}'
    input_df = pd.read_excel(BytesIO(await document.read()))

    # Clean row with same value as header
    header_list = input_df.columns.tolist()
    header_list = [header for header in header_list if "Unnamed" not in header]

    mask = input_df.apply(lambda row: all(row[i] == header_list[i] for i in range(len(header_list))), axis=1)
    true_indices = [idx for idx in mask.index if mask[idx]]

    output_df = matchSKU(input_df[true_indices[-1]+1:], db_df, "ATLANTA")
    generate_pdf(output_df, out_filepath)
        
    return FileResponse(
            path=out_filepath,
            media_type="application/pdf",
            filename=out_filename
        )

        
        
@generator_router.post("/generate/stream/market/{market}")
async def generate_stream( 
    market: str,
    document: UploadFile = File(...)
    ):
    print(market)
    return StreamingResponse(
            generate_matched_pdf(BytesIO(await document.read()), market),
            media_type="text/event-stream",
            #media_type="application/octet-stream",  # Or specific MIME type like "text/plain", "image/jpeg"
            headers={
                "Content-Disposition": f"attachment; filename=SKUfilled_outputDocument.pdf",
                "Connection": "keep-alive",
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            }
        )

async def generate_matched_pdf(
    document,
    market
) -> AsyncGenerator[str, None]:

    try:
        out_filedir = 'out'
        out_filename = "output_document"
        excel_filepath = f'{out_filedir}/{out_filename}.xlsx'
        pdf_filepath = f'{out_filedir}/{out_filename}.pdf'
        
        # Load the input Excel file with openpyxl to preserve formatting
        workbook = openpyxl.load_workbook(document)

        # input_df = pd.read_excel(document)
        input_df = pd.read_excel(document, sheet_name="OVERALL SUMMARY")

        # Clean row with same value as header
        header_list = input_df.columns.tolist()
        header_list = [header for header in header_list if "Unnamed" not in header]
        
        mask = input_df.apply(lambda row: all(row[col] == col for col in header_list), axis=1)

        true_indices = [idx for idx in mask.index if mask[idx]]
        
        yield format_sse_event(SKUStreamEventType.GENERATE, 'SKU Matching started')
        # Decide start row safely
        if true_indices:
            start_row = true_indices[-1] + 1
        else:
            # If no duplicate header rows found, just start from first row
            start_row = 0
        
        output_df = matchSKU(input_df.iloc[start_row:], db_df, market)
        
        # Generate and Stream PDF
        generate_pdf(output_df, pdf_filepath)
        with open(pdf_filepath, 'rb') as f:
            binary_data = f.read()
            binary_data = base64.b64encode(binary_data).decode('utf-8')
            yield format_sse_event(SKUStreamEventType.PDF, f'data:application/pdf;base64,{binary_data}')
        
        # Generate and Stream Excel
        generate_worksheet(workbook, start_row, input_df, output_df, excel_filepath)
        # generate_excel(output_df, excel_filepath)
        with open(excel_filepath, 'rb') as f:
            binary_data = f.read()
            binary_data = base64.b64encode(binary_data).decode('utf-8')
            yield format_sse_event(SKUStreamEventType.EXCEL, f'data:application/vnd.openxmlformats-officedocument.spreadsheetml.sheet;base64,{binary_data}')
        
        yield format_sse_event(SKUStreamEventType.COMPLETED, "Completed generation stream")

    except Exception as e:
        print(f"Failed to load generate matches: {e}")
        yield format_sse_event(SKUStreamEventType.ERROR, f"Failed to generate matches: {e}")
        
def format_sse_event(event_type: SKUStreamEventType, content: Any) -> str:
    """
    Formats data as a Server-Sent Events (SSE) message.
    """
    api_response = APIResponse(
        status=200,
        message=f"Stream {event_type.value} event",
        data=content,
    )
    json_data_string = api_response.model_dump_json()

    return f"event: {event_type.value}\ndata: {json_data_string}\n\n"

