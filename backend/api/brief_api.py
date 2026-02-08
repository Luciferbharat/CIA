from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
import os
import json
from backend.config import config

router = APIRouter()

@router.get("/latest")
async def get_latest_brief():
    brief_file = os.path.join("data/briefs", "latest_brief.json")
    if not os.path.exists(brief_file):
        return {"status": "error", "message": "No brief generated yet. Ingest data first."}
    
    try:
        with open(brief_file, "r") as f:
            return json.load(f)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/download")
async def download_brief():
    """Serves the generated PDF strategy brief."""
    pdf_file = os.path.join("data/briefs", "latest_brief.pdf")
    if not os.path.exists(pdf_file):
        raise HTTPException(status_code=404, detail="PDF brief not found.")
    
    return FileResponse(
        pdf_file, 
        media_type="application/pdf", 
        filename=f"Pharma_Strategy_Brief_{os.path.basename(pdf_file)}"
    )
