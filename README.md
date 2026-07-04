# StreamSnatch

A local-only web app for downloading media from a URL: paste a link, pick a quality, and it lands on your own machine. No cloud, no hosting, no accounts, no Docker — everything runs on `127.0.0.1`.

> **Usage note:** Only use this to download content you have the right to download (your own uploads, public-domain media, or content a site explicitly allows you to save). Respect the terms of service of any site you paste a link from.

---

## Table of contents

- [Features](#features)
- [Stack](#stack)
- [Requirements](#requirements)
- [Setup](#setup)
- [Running the app](#running-the-app)
- [How it works](#how-it-works)
- [API reference](#api-reference)
- [Project structure](#project-structure)
- [Known limitations](#known-limitations)
- [Roadmap](#roadmap)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- 🔍 **Detect before you download** — pulls title, thumbnail, duration, uploader, and every available resolution without downloading anything
- ⬇️ **Background downloads** — requests return instantly; the actual download runs in a background thread
- 📊 **Live progress** — status, percentage, speed, and ETA, updated in real time
- ⏹️ **Cancel mid-download** — abort a running download cleanly
- 🕒 **Searchable history** — every attempt (finished, failed, or cancelled) is logged, searchable, and removable
- 🖥️ **Zero build step frontend** — plain HTML/CSS/JS served directly by the backend, one URL to remember

## Stack

| Layer     | Technology                              |
|-----------|------------------------------------------|
| Backend   | FastAPI · SQLAlchemy · SQLite · yt-dlp   |
| Frontend  | Vanilla HTML / CSS / JS (no build tools) |
| Storage   | Files in `downloads/`, history in `database.db` |

## Requirements

- Python 3.10+
- [FFmpeg](https://ffmpeg.org/download.html) on your `PATH` — required by yt-dlp to merge separate video and audio streams; without it, some high-resolution downloads will fail

## Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

## Running the app

```bash
cd backend
uvicorn app:app --reload
```

Then open **http://127.0.0.1:8000** in your browser. The FastAPI backend serves the frontend directly, so that's the only URL you need — no separate static server, no CORS configuration required.

Interactive API docs (useful for testing endpoints directly) are available at **http://127.0.0.1:8000/docs**.

## How it works

1. **Detect** — paste a URL and click *Detect*. The backend calls `yt_dlp.extract_info(url, download=False)` to pull metadata without downloading anything.
2. **Choose a quality** and click *Download*. The backend assigns a UUID, writes a `queued` row to SQLite, and returns the ID immediately — the download itself runs in a background thread.
3. **Live progress** — the frontend polls `/api/progress/{id}` once a second for status, percentage, speed, and ETA, sourced from yt-dlp's progress hook.
4. **Finish** — on success, the file path is written to SQLite and the file stays in `downloads/`. On failure, the error is recorded and surfaced in the UI.
5. **Cancel** — clicking *Cancel* sets a flag checked on the next progress-hook callback, aborting the download mid-stream.
6. **History** — every attempt is queryable and searchable by title on the History tab, and removable from there too.

## API reference

| Method | Path                          | Purpose                                     |
|--------|-------------------------------|----------------------------------------------|
| POST   | `/api/detect`                 | Look up metadata for a URL, no download       |
| POST   | `/api/download`                | Start a download, returns a `download_id`     |
| GET    | `/api/progress`               | All in-progress downloads                     |
| GET    | `/api/progress/{download_id}` | Status of one download                        |
| POST   | `/api/cancel/{download_id}`   | Cancel an in-progress download                |
| GET    | `/api/history?q=`             | Search download history (SQLite)              |
| DELETE | `/api/history/{item_id}`      | Remove a history entry, optionally its file   |
| GET    | `/api/stats`                  | Total / active / completed counts             |
| GET    | `/api/settings`                | Current download folder path                  |

## Project structure

```
StreamSnatch/
├── backend/
│   ├── app.py              FastAPI routes
│   ├── config.py           Paths, allowed URL schemes
│   ├── database.py         SQLAlchemy engine/session
│   ├── models.py           Download table
│   ├── schemas.py          Pydantic request/response models
│   ├── downloader.py       yt-dlp wrapper: detect + download
│   ├── download_manager.py In-memory live progress + cancel flags
│   └── requirements.txt
├── frontend/
│   ├── index.html          Paste a link, detect, download
│   ├── history.html        Search / review / delete past downloads
│   ├── settings.html       Local paths + about
│   ├── css/style.css
│   └── js/{api,app,history,settings}.js
├── downloads/               Where files are saved
└── database.db              Created automatically on first run
```

## Known limitations

These are by design, given this is a local, single-user prototype:

- No hard concurrency cap or queue depth limit — starting many downloads at once will use more CPU/bandwidth proportionally
- No authentication — meant for a single person on their own machine, not multi-user or internet-facing use
- Detection can occasionally fail if a source site changes its page structure; this is usually a yt-dlp extractor issue rather than a bug here, and running `pip install -U yt-dlp` often resolves it

## Roadmap

Ideas for future iterations (not yet implemented):

- [ ] Concurrency limits / download queueing
- [ ] Batch and playlist downloads
- [ ] Optional authentication for shared/networked use
- [ ] Packaged desktop build (no manual `venv`/`uvicorn` steps)

## Contributing

Issues and pull requests are welcome. If you're proposing a larger change, please open an issue first to discuss what you'd like to change.

## License

*No license has been added to this project yet.* Until one is added, all rights are reserved by default — consider adding an [MIT](https://choosealicense.com/licenses/mit/) or similar permissive license if you intend for others to reuse this code.
