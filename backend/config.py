"""
Central configuration for the StreamSnatch backend.

Everything is derived from this file's own location (BASE_DIR), so the
app works correctly no matter what directory you launch uvicorn from,
and no matter whether you're on Windows, macOS, or Linux.
"""

import os

# backend/ directory (where this file lives)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Project root (one level up from backend/)
PROJECT_ROOT = os.path.dirname(BASE_DIR)

# Where downloaded media files are stored
DOWNLOAD_FOLDER = os.path.join(PROJECT_ROOT, "downloads")
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

# Where the frontend static files live
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

# SQLite database file (absolute path avoids "relative to cwd" bugs)
DATABASE_PATH = os.path.join(PROJECT_ROOT, "database.db")
DATABASE_URL = f"sqlite:///{DATABASE_PATH}"

# Allowed URL schemes, purely a sanity check before handing a URL to yt-dlp
ALLOWED_SCHEMES = ("http://", "https://")
