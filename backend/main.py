import os
import uuid
import threading
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from pipeline.worker import CaptionWorker
from styles import list_styles

# Load model ONCE at startup — reused across all requests
print("Loading Whisper model (one-time)...")
_worker = CaptionWorker(
    whisper_model_size="small",
    device="cpu",
    compute_type="int8",
    caption_language="auto",
    hindi_accuracy_mode="balanced",
)
print("Whisper model loaded and ready.")

app = FastAPI(
    title="ORYN Caption Engine",
    description="AI-powered caption generation API for video/audio files",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "storage/uploads"
EXPORT_DIR = BASE_DIR / "storage/exports"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
EXPORT_DIR.mkdir(parents=True, exist_ok=True)

app.mount("/storage", StaticFiles(directory=str(BASE_DIR / "storage")), name="storage")

jobs: dict = {}

TEMPLATES = {
    "capcut": {"id": "capcut", "name": "CapCut Style", "description": "Clean white text, cinematic feel"},
    "hormozi": {"id": "hormozi", "name": "Hormozi Style", "description": "Bold pop text with emphasis"},
    "minimal": {"id": "minimal", "name": "Minimal", "description": "Small subtle text"},
    "podcast": {"id": "podcast", "name": "Podcast", "description": "Podcast-style captions"},
    "cinematic_multilayer": {"id": "cinematic_multilayer", "name": "Cinematic Multilayer", "description": "Layered cinematic captions"},
    "glass": {"id": "glass", "name": "Glass Style", "description": "Frosted glass panel with word highlighting"},
}

AVAILABLE_STYLES = list_styles()

LANGUAGES = ["auto", "english", "hindi", "hinglish"]
POSITIONS = ["top", "center", "bottom"]


class JobStatus(BaseModel):
    job_id: str
    status: str
    progress: int
    message: str
    result: dict | None = None


def run_caption_job(job_id: str, video_path: str, template: str, language: str, position: str = "bottom", rotation: int = 0, font_size: int = 0, max_words: int = 0):
    try:
        os.chdir(BASE_DIR)

        jobs[job_id]["status"] = "processing"
        jobs[job_id]["progress"] = 10
        jobs[job_id]["message"] = "Processing video..."

        _worker.selected_template = template
        _worker.caption_language = language
        if max_words > 0:
            _worker.chunker.max_words_per_caption = max_words
        worker = _worker

        jobs[job_id]["progress"] = 20
        jobs[job_id]["message"] = "Extracting audio..."

        result = worker.process(video_path, caption_language=language, position=position, rotation=rotation, font_size=font_size)

        if result.get("success"):
            jobs[job_id]["status"] = "completed"
            jobs[job_id]["progress"] = 100
            jobs[job_id]["message"] = "Captions generated successfully"
            jobs[job_id]["result"] = result
        else:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["progress"] = 0
            jobs[job_id]["message"] = result.get("error", "Unknown error")
            jobs[job_id]["result"] = result

    except Exception as e:
        jobs[job_id]["status"] = "failed"
        jobs[job_id]["progress"] = 0
        jobs[job_id]["message"] = str(e)


@app.get("/")
def root():
    return {"service": "ORYN Caption Engine", "status": "running", "version": "1.0.0"}


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a video file, strip rotation metadata, return preview URL."""
    ext = Path(file.filename).suffix.lower()
    if ext not in {".mp4", ".webm", ".mov", ".mkv"}:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {ext}")

    file_id = str(uuid.uuid4())[:8]
    safe_name = f"{file_id}{ext}"
    save_path = UPLOAD_DIR / safe_name

    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    return {
        "filename": safe_name,
        "preview_url": f"/storage/uploads/{safe_name}",
        "file_path": str(save_path.resolve()),
    }


@app.get("/api/templates")
def get_templates():
    return {"templates": list(TEMPLATES.values())}


@app.get("/api/languages")
def get_languages():
    return {"languages": LANGUAGES}


@app.post("/api/caption/generate")
async def generate_captions(
    file: UploadFile = File(...),
    template: str = Form("capcut"),
    language: str = Form("auto"),
    position: str = Form("bottom"),
    rotation: int = Form(0),
    font_size: int = Form(0),
    max_words: int = Form(0),
):
    """Upload a video and generate captions in one call."""
    ext = Path(file.filename).suffix.lower()
    if ext not in {".mp4", ".webm", ".mov", ".mkv"}:
        raise HTTPException(status_code=400, detail=f"Unsupported format: {ext}. Only video files accepted (MP4, WebM, MOV, MKV)")

    if template not in TEMPLATES:
        raise HTTPException(status_code=400, detail=f"Invalid template. Choose from: {list(TEMPLATES.keys())}")

    if language not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Invalid language. Choose from: {LANGUAGES}")

    if position not in POSITIONS:
        raise HTTPException(status_code=400, detail=f"Invalid position. Choose from: {POSITIONS}")

    file_id = str(uuid.uuid4())[:8]
    safe_name = f"{file_id}{ext}"
    save_path = UPLOAD_DIR / safe_name

    with open(save_path, "wb") as f:
        content = await file.read()
        f.write(content)

    abs_path = str(save_path.resolve())

    job_id = str(uuid.uuid4())[:12]
    jobs[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "progress": 0,
        "message": "Job queued",
        "result": None,
        "created_at": datetime.now().isoformat(),
        "template": template,
        "language": language,
        "position": position,
        "file_path": abs_path,
    }

    thread = threading.Thread(
        target=run_caption_job,
        args=(job_id, abs_path, template, language, position, rotation, font_size, max_words),
        daemon=True,
    )
    thread.start()

    return {
        "job_id": job_id,
        "status": "queued",
        "message": "Caption generation started",
        "file_path": abs_path,
    }


@app.get("/api/caption/status/{job_id}")
def get_job_status(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    return {
        "job_id": job["job_id"],
        "status": job["status"],
        "progress": job["progress"],
        "message": job["message"],
        "result": job.get("result"),
    }


@app.get("/api/caption/download/{job_id}")
def download_video(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")

    result = job.get("result", {})
    video_path = result.get("final_video_path")

    if not video_path or not Path(video_path).exists():
        raise HTTPException(status_code=404, detail="Output video not found")

    return FileResponse(
        path=video_path,
        media_type="video/mp4",
        filename=Path(video_path).name,
    )


@app.get("/api/caption/download-srt/{job_id}")
def download_srt(job_id: str):
    if job_id not in jobs:
        raise HTTPException(status_code=404, detail="Job not found")

    job = jobs[job_id]
    if job["status"] != "completed":
        raise HTTPException(status_code=400, detail="Job not completed yet")

    result = job.get("result", {})
    ass_path = result.get("ass_path")

    if not ass_path or not Path(ass_path).exists():
        raise HTTPException(status_code=404, detail="Subtitle file not found")

    return FileResponse(
        path=ass_path,
        media_type="text/plain",
        filename=Path(ass_path).name,
    )


@app.get("/api/jobs")
def list_jobs():
    return {
        "jobs": [
            {
                "job_id": j["job_id"],
                "status": j["status"],
                "progress": j["progress"],
                "message": j["message"],
                "template": j.get("template"),
                "created_at": j.get("created_at"),
            }
            for j in jobs.values()
        ]
    }
