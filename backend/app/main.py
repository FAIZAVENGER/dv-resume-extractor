import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from dotenv import load_dotenv

from .parser import extract_resume_text
from .ai_extractor import extract_projects_with_groq
from .rules import run_rule_engine
from .schemas import ProcessResponse, ExportRequest
from .export import export_txt, export_docx

load_dotenv()

app = FastAPI(title="DV Resume Project Extractor")

frontend_origin = os.environ.get("FRONTEND_ORIGIN", "http://localhost:5173")
# Matches the stable production URL AND every random Vercel preview URL
# (e.g. https://dv-resume-extractor-gs9d0gcq6-faizavengers-projects.vercel.app)
# for the same project, so preview deployments don't get CORS-blocked.
vercel_preview_regex = r"^https://dv-resume-extractor(-[a-z0-9]+)?(-faizavengers-projects)?\.vercel\.app$"

app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_origin, "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_origin_regex=vercel_preview_regex,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.post("/api/process", response_model=ProcessResponse)
async def process_resume(file: UploadFile = File(...)):
    if not file.filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(400, "Only .pdf and .docx files are supported.")

    file_bytes = await file.read()

    # Step 2: Extract Resume Text
    try:
        resume_text = extract_resume_text(file.filename, file_bytes)
    except Exception as e:
        raise HTTPException(400, f"Could not read file: {e}")

    if not resume_text.strip():
        raise HTTPException(400, "No text could be extracted from this file.")

    # Step 3 + 4: Send text to AI, extract projects
    try:
        extraction = extract_projects_with_groq(resume_text)
    except Exception as e:
        raise HTTPException(502, f"AI extraction failed: {e}")

    if not extraction.raw_projects:
        raise HTTPException(422, "No projects were found in this resume.")

    # Steps 5-9: categorize, format durations, detect TB creation, merge, build output
    formatted_output, final_projects = run_rule_engine(extraction.raw_projects)

    return ProcessResponse(
        formatted_output=formatted_output,
        projects=final_projects,
        raw_resume_text=resume_text,
    )


@app.post("/api/export")
def export_result(req: ExportRequest):
    if req.file_format == "txt":
        content = export_txt(req.formatted_output)
        return Response(
            content=content,
            media_type="text/plain",
            headers={"Content-Disposition": "attachment; filename=dv_projects.txt"},
        )
    elif req.file_format == "docx":
        content = export_docx(req.formatted_output)
        return Response(
            content=content,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": "attachment; filename=dv_projects.docx"},
        )
    else:
        raise HTTPException(400, "file_format must be 'txt' or 'docx'.")
