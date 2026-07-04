import os
import threading

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import desc

from config import FRONTEND_DIR, DOWNLOAD_FOLDER
from database import Base, engine, get_db
from models import Download
from schemas import (
    DetectRequest, DetectResponse,
    DownloadRequest, DownloadStartResponse,
    ProgressStatus, HistoryItem,
)
import downloader
import download_manager as dm

Base.metadata.create_all(bind=engine)

app = FastAPI(title="StreamSnatch")

# Same-origin static frontend is served below, but CORS is enabled too in
# case you open the frontend separately (e.g. via `python -m http.server`).
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# API routes
# ---------------------------------------------------------------------------

@app.get("/api/stats")
def stats(db: Session = Depends(get_db)):
    total = db.query(Download).count()
    completed = db.query(Download).filter(Download.status == "finished").count()
    active = len(dm.get_all())
    return {"downloads": total, "queue": active, "completed": completed}


@app.post("/api/detect", response_model=DetectResponse)
def detect(request: DetectRequest):
    try:
        info = downloader.detect_media(request.url)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=422, detail=f"Could not read this URL: {exc}")
    return info


@app.post("/api/download", response_model=DownloadStartResponse)
def download(req: DownloadRequest):
    download_id = downloader.create_download(
        url=req.url,
        format_id=req.format_id,
        title=req.title,
        resolution=req.resolution,
        ext=req.ext,
    )

    thread = threading.Thread(
        target=downloader.run_download,
        args=(download_id, req.url, req.format_id, req.title, req.resolution, req.ext),
        daemon=True,
    )
    thread.start()

    return DownloadStartResponse(download_id=download_id, message="Download started")


@app.get("/api/progress")
def progress_all():
    """All currently active downloads, keyed by download_id."""
    return dm.get_all()


@app.get("/api/progress/{download_id}", response_model=ProgressStatus)
def progress_one(download_id: str):
    state = dm.get(download_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Unknown or completed download_id")
    return ProgressStatus(download_id=download_id, **state)


@app.post("/api/cancel/{download_id}")
def cancel(download_id: str):
    ok = dm.request_cancel(download_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Unknown or already-finished download_id")
    return {"message": "Cancellation requested"}


@app.get("/api/history", response_model=list[HistoryItem])
def history(q: str = "", db: Session = Depends(get_db)):
    query = db.query(Download).order_by(desc(Download.created_at))
    if q:
        query = query.filter(Download.title.ilike(f"%{q}%"))
    return query.all()


@app.delete("/api/history/{item_id}")
def delete_history_item(item_id: int, delete_file: bool = False, db: Session = Depends(get_db)):
    record = db.query(Download).filter(Download.id == item_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="History item not found")

    if delete_file and record.file_path and os.path.exists(record.file_path):
        try:
            os.remove(record.file_path)
        except OSError:
            pass

    db.delete(record)
    db.commit()
    return {"message": "Deleted"}


@app.get("/api/settings")
def get_settings():
    return {"download_folder": DOWNLOAD_FOLDER}


# ---------------------------------------------------------------------------
# Frontend (served from the same origin — no CORS headaches, one command
# to run the whole app)
# ---------------------------------------------------------------------------

app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
