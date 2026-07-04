"""
In-memory state for downloads that are currently in progress.

This is intentionally separate from the database: the DB is the durable
record (history), while this dict is the fast, ephemeral "what's happening
right now" view the frontend polls once a second. A dedicated lock keeps it
safe to read/write from multiple threads (each download runs in its own
worker thread).
"""

import threading

# download_id -> { progress, speed, eta, status, title, error_message }
active_downloads: dict[str, dict] = {}

# download_id -> True once the user asks to cancel it. Checked inside the
# yt-dlp progress hook so cancellation happens promptly mid-download.
cancel_flags: dict[str, bool] = {}

_lock = threading.Lock()


def register(download_id: str, title: str = "Unknown title") -> None:
    with _lock:
        active_downloads[download_id] = {
            "title": title,
            "progress": 0,
            "speed": "-",
            "eta": "-",
            "status": "starting",
            "error_message": "",
        }
        cancel_flags[download_id] = False


def update(download_id: str, **fields) -> None:
    with _lock:
        if download_id in active_downloads:
            active_downloads[download_id].update(fields)


def get(download_id: str) -> dict | None:
    with _lock:
        return dict(active_downloads[download_id]) if download_id in active_downloads else None


def get_all() -> dict:
    with _lock:
        return {k: dict(v) for k, v in active_downloads.items()}


def request_cancel(download_id: str) -> bool:
    with _lock:
        if download_id not in active_downloads:
            return False
        cancel_flags[download_id] = True
        return True


def is_cancelled(download_id: str) -> bool:
    with _lock:
        return cancel_flags.get(download_id, False)


def forget(download_id: str) -> None:
    """Drop an entry once it's finished and safely recorded in the DB."""
    with _lock:
        active_downloads.pop(download_id, None)
        cancel_flags.pop(download_id, None)


class DownloadCancelled(Exception):
    """Raised inside the progress hook to abort an in-progress download."""
