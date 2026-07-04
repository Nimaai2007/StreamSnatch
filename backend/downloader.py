"""
Wraps yt-dlp for two jobs:

1. detect_media(url)             -> pull metadata + available qualities, no download
2. create_download(...)          -> registers a download and returns its id instantly
3. run_download(download_id, ...) -> does the real work (meant for a worker thread),
                                      reporting progress via download_manager and
                                      persisting the final result to the database.

Note on scope: this app only downloads media from URLs you provide. Some
sites explicitly allow this; others restrict it in their terms of service.
Only use it for content you have the right to download.
"""

import os
import uuid
import traceback

import yt_dlp

from config import DOWNLOAD_FOLDER
from database import SessionLocal
from models import Download
import download_manager as dm


# ---------------------------------------------------------------------------
# Detection (metadata only, no download)
# ---------------------------------------------------------------------------

def detect_media(url: str) -> dict:
    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)

    # A playlist/search result: use the first entry so the UI always gets
    # a single, concrete item to show.
    if info.get("_type") == "playlist" and info.get("entries"):
        info = info["entries"][0]

    qualities = []
    for fmt in info.get("formats", []) or []:
        height = fmt.get("height")
        vcodec = fmt.get("vcodec")
        if not height or vcodec == "none":
            continue
        qualities.append({
            "format_id": fmt["format_id"],
            "resolution": f"{height}p",
            "ext": fmt.get("ext", "mp4"),
            "note": fmt.get("format_note"),
            "filesize_approx": fmt.get("filesize") or fmt.get("filesize_approx"),
        })

    # De-duplicate by (resolution, ext), keep the first/best match seen.
    seen = set()
    unique = []
    for q in sorted(qualities, key=lambda q: int(q["resolution"].rstrip("p")), reverse=True):
        key = (q["resolution"], q["ext"])
        if key not in seen:
            seen.add(key)
            unique.append(q)

    return {
        "title": info.get("title"),
        "thumbnail": info.get("thumbnail"),
        "duration": info.get("duration"),
        "uploader": info.get("uploader"),
        "source_url": url,
        "qualities": unique,
    }


# ---------------------------------------------------------------------------
# Download
# ---------------------------------------------------------------------------

def _safe_percent(d: dict) -> float:
    """
    Compute progress as a float 0-100 from byte counts. This is more
    reliable than parsing '_percent_str', which can contain ANSI colour
    codes or not be present at all on every hook call.
    """
    total = d.get("total_bytes") or d.get("total_bytes_estimate")
    downloaded = d.get("downloaded_bytes")
    if total and downloaded is not None:
        return round((downloaded / total) * 100, 1)
    return 0.0


def _progress_hook(download_id: str):
    def hook(d):
        if dm.is_cancelled(download_id):
            raise dm.DownloadCancelled(f"Download {download_id} cancelled by user")

        if d["status"] == "downloading":
            dm.update(
                download_id,
                progress=_safe_percent(d),
                speed=(d.get("_speed_str") or "-").strip(),
                eta=(d.get("_eta_str") or "-").strip(),
                status="downloading",
            )
        elif d["status"] == "finished":
            dm.update(download_id, progress=100.0, status="processing")

    return hook


def _persist_result(download_id, url, format_id, resolution, ext,
                     status, file_path="", error_message="", title=None):
    """Write the final state of a download to SQLite using its own session
    (worker threads must not share the request-scoped session)."""
    db = SessionLocal()
    try:
        record = db.query(Download).filter(Download.download_id == download_id).first()
        if record is None:
            record = Download(
                download_id=download_id,
                url=url,
                format_id=format_id,
                resolution=resolution or "-",
                ext=ext or "-",
            )
            db.add(record)

        if title:
            record.title = title
        record.status = status
        record.file_path = file_path
        record.error_message = error_message
        if status in ("finished", "error", "cancelled"):
            from datetime import datetime
            record.completed_at = datetime.utcnow()
        if status == "finished":
            record.progress = 100

        db.commit()
    finally:
        db.close()


def create_download(url: str, format_id: str, title: str = None,
                     resolution: str = None, ext: str = None) -> str:
    """
    Registers a new download (in-memory + DB) and returns its unique id
    immediately. The actual network work happens later in run_download(),
    which the API layer runs on a background thread — this split is what
    lets the API respond with a real id right away instead of blocking.
    """
    download_id = str(uuid.uuid4())
    dm.register(download_id, title=title or "Fetching info...")
    _persist_result(
        download_id, url, format_id, resolution, ext,
        status="queued", title=title,
    )
    return download_id


def run_download(download_id: str, url: str, format_id: str, title: str = None,
                  resolution: str = None, ext: str = None) -> None:
    """Does the actual download. Intended to run inside a worker thread."""
    dm.update(download_id, status="starting")
    _persist_result(
        download_id, url, format_id, resolution, ext,
        status="starting", title=title,
    )

    options = {
        "format": f"{format_id}+bestaudio/best/{format_id}",
        "outtmpl": os.path.join(DOWNLOAD_FOLDER, "%(title)s.%(ext)s"),
        "merge_output_format": "mp4",
        "progress_hooks": [_progress_hook(download_id)],
        "quiet": True,
        "no_warnings": True,
    }

    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
            final_path = ydl.prepare_filename(info)
            # If ffmpeg merged into a different container, point at that file.
            if options.get("merge_output_format"):
                root, _ = os.path.splitext(final_path)
                merged = root + "." + options["merge_output_format"]
                if os.path.exists(merged):
                    final_path = merged

        dm.update(download_id, status="finished", progress=100.0,
                   title=info.get("title", title or "Unknown title"))
        _persist_result(
            download_id, url, format_id, resolution, ext,
            status="finished", file_path=final_path,
            title=info.get("title", title),
        )

    except dm.DownloadCancelled:
        dm.update(download_id, status="cancelled")
        _persist_result(
            download_id, url, format_id, resolution, ext,
            status="cancelled", error_message="Cancelled by user",
        )

    except Exception as exc:  # noqa: BLE001 - surface any yt-dlp/ffmpeg failure to the UI
        error_message = str(exc) or exc.__class__.__name__
        traceback.print_exc()
        dm.update(download_id, status="error", error_message=error_message)
        _persist_result(
            download_id, url, format_id, resolution, ext,
            status="error", error_message=error_message,
        )
