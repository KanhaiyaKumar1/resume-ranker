"""
api.py
------
FastAPI backend — exposes /analyze endpoint consumed by Streamlit UI.
Run with:  uvicorn api:app --reload --port 8000
"""

import os
from fastapi import FastAPI, File, Form, UploadFile, HTTPException
from typing import List, Annotated
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from parser import parse_resume, file_to_text
from ranker import rank_resumes

app = FastAPI(title="ResumeRank API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {"message": "ResumeRank API is running. Use /analyze to rank resumes."}


@app.get("/health")
async def health():
    try:
        import pdfplumber
        pdf_ok = True
    except ImportError:
        pdf_ok = False
    try:
        import docx
        docx_ok = True
    except ImportError:
        docx_ok = False
    return {"status": "ok", "pdf_support": pdf_ok, "docx_support": docx_ok}


@app.post("/analyze")
async def analyze(
    job_description: str = Form(...),
    resumes: List[UploadFile] = File(...),
):
    if not job_description.strip():
        raise HTTPException(status_code=400, detail="Job description cannot be empty.")

    valid_files = [f for f in resumes if f.filename]
    if not valid_files:
        raise HTTPException(status_code=400, detail="Upload at least one resume file.")

    parsed_list = []
    errors      = []

    for upload in valid_files:
        try:
            raw_bytes = await upload.read()
            text = file_to_text(upload.filename, raw_bytes)
            if not text.strip():
                errors.append(f"{upload.filename}: Could not extract any text.")
                continue
            data = parse_resume(text)
            data["filename"] = upload.filename
            parsed_list.append(data)
        except Exception as exc:
            errors.append(f"{upload.filename}: {str(exc)}")

    if not parsed_list:
        raise HTTPException(
            status_code=400,
            detail={"message": "No readable resumes found.", "errors": errors},
        )

    ranked = rank_resumes(job_description, parsed_list)

    # Strip raw_text before sending (keeps response light)
    for r in ranked:
        r.pop("raw_text", None)

    return JSONResponse({"results": ranked, "total": len(ranked), "errors": errors})