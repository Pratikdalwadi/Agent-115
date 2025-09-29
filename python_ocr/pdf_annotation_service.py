"""
PDF Annotation Service with PyMuPDF integration
Provides REST API endpoints for annotating PDFs with bounding boxes
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import tempfile
import os
import shutil
import uuid
from pathlib import Path
from annotate_boxes import draw_green_boxes, plumber_to_fitz_rect
import fitz  # PyMuPDF

app = FastAPI(title="PDF Annotation Service", version="1.0.0")

class AnnotationRequest(BaseModel):
    targets: List[str] = ["YES"]
    case_insensitive: bool = True
    border_width: float = 1.5
    color: Optional[tuple] = (0, 0.8, 0)  # Green by default

class AnnotationResponse(BaseModel):
    success: bool
    message: str
    annotated_file_path: Optional[str] = None
    total_annotations: int = 0

@app.post("/annotate", response_model=AnnotationResponse)
async def annotate_pdf(
    file: UploadFile = File(...),
    targets: str = "YES",
    case_insensitive: bool = True,
    border_width: float = 1.5
):
    """
    Annotate a PDF file by drawing green boxes around specified target words
    """
    if not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    # Parse targets
    target_list = [t.strip() for t in targets.split(',') if t.strip()]
    if not target_list:
        target_list = ["YES"]
    
    # Create temporary files
    temp_dir = tempfile.mkdtemp()
    input_path = os.path.join(temp_dir, f"input_{uuid.uuid4().hex}.pdf")
    output_path = os.path.join(temp_dir, f"annotated_{uuid.uuid4().hex}.pdf")
    
    try:
        # Save uploaded file
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Count annotations before processing
        doc = fitz.open(input_path)
        total_annotations = 0
        normalized_targets = {t.casefold() if case_insensitive else t for t in target_list}
        
        for page in doc:
            words = page.get_text("words") or []
            for x0, y0, x1, y1, text, *_ in words:
                key = text.casefold() if case_insensitive else text
                if key in normalized_targets:
                    total_annotations += 1
        doc.close()
        
        # Perform annotation
        draw_green_boxes(
            input_path, 
            output_path, 
            targets=tuple(target_list),
            case_insensitive=case_insensitive,
            border_width=border_width
        )
        
        return AnnotationResponse(
            success=True,
            message=f"Successfully annotated PDF with {total_annotations} boxes",
            annotated_file_path=output_path,
            total_annotations=total_annotations
        )
        
    except Exception as e:
        # Cleanup
        if os.path.exists(temp_dir):
            shutil.rmtree(temp_dir)
        raise HTTPException(status_code=500, detail=f"Annotation failed: {str(e)}")

@app.get("/download/{file_id}")
async def download_annotated_pdf(file_id: str):
    """
    Download an annotated PDF file
    """
    # In a real implementation, you'd map file_id to actual file paths
    # For now, this is a placeholder
    file_path = f"/tmp/annotated_{file_id}.pdf"
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    return FileResponse(
        file_path,
        media_type="application/pdf",
        filename=f"annotated_{file_id}.pdf"
    )

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "PDF Annotation Service"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8001)