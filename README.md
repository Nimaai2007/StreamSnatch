# StreamSnatch

A local-only prototype: paste a media URL, pick a quality, and download it to
your own machine. No cloud, no hosting, no accounts, no Docker — everything
runs on `127.0.0.1`.

> Only use this to download content you have the right to download (your own
> uploads, public-domain media, or content a site explicitly allows you to
> save). Respect the terms of service of any site you paste a link from.

## Stack

- **Backend:** FastAPI + SQLAlchemy (SQLite) + yt-dlp
- **Frontend:** plain HTML / CSS / JS (no build step)
- **Storage:** downloaded files land in `downloads/`, history lives in `database.db`

## Setup

You'll need Python 3.10+ and [FFmpeg](https://ffmpeg.org/download.html) on your
PATH (FFmpeg lets yt-dlp merge separate video+audio streams into one file;
without it, some high-resolution downloads will fail).

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

## Run

```bash
cd backend
uvicorn app:app --reload
```

Then open **http://127.0.0.1:8000** in your browser. The FastAPI backend
serves the frontend directly, so that's the only URL you need — no separate
static server, no CORS setup required.

Interactive API docs (useful for testing endpoints directly): 
**http://127.0.0.1:8000/docs**

## How it works

1. **Detect** — paste a URL and click Detect. The backend calls
   `yt_dlp.extract_info(url, download=False)` to pull the title, thumbnail,
   duration, uploader, and every available resolution, without downloading
   anything.
2. **Choose a quality** and click Download. The backend immediately assigns
   the download a UUID, writes a `queued` row to SQLite, and returns the id —
   the actual download runs in a background thread so the request returns
   instantly.
3. **Live progress** — the frontend polls `/api/progress/{id}` once a second
   for status, percentage, speed, and ETA, pulled from yt-dlp's progress hook.
4. **Finish** — on success the file path is written to SQLite and the file is
   left in `downloads/`. On failure, the error message is recorded and shown
   in the UI instead of the app silently hanging.
5. **Cancel** — clicking Cancel sets a flag that's checked on the very next
   progress-hook callback, so the yt-dlp download aborts mid-stream.
6. **History** — every attempt (finished, failed, or cancelled) is queryable
   and searchable by title on the History tab, and removable from there too.

## API reference

| Method | Path                        | Purpose                                   |
|--------|-----------------------------|--------------------------------------------|
| POST   | `/api/detect`                | Look up metadata for a URL, no download    |
| POST   | `/api/download`              | Start a download, returns a `download_id`  |
| GET    | `/api/progress`              | All in-progress downloads                  |
| GET    | `/api/progress/{download_id}`| Status of one download                     |
| POST   | `/api/cancel/{download_id}`  | Cancel an in-progress download             |
| GET    | `/api/history?q=`            | Search download history (SQLite)           |
| DELETE | `/api/history/{item_id}`     | Remove a history entry, optionally its file|
| GET    | `/api/stats`                 | Total / active / completed counts          |
| GET    | `/api/settings`               | Current download folder path               |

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
│   ├── settings.html        Local paths + about
│   ├── css/style.css
│   └── js/{api,app,history,settings}.js
├── downloads/               Where files are saved
└── database.db              Created automatically on first run
```

## Known limitations (by design, for a local prototype)

- Downloads run one background thread each — there's no hard concurrency cap
  or queue depth limit, so starting many at once will use more CPU/bandwidth
  proportionally.
- No authentication — this is meant for a single person on their own machine,
  not multi-user or internet-facing use.
- Some sites change their page structure often; if detection fails for a
  specific URL, that's usually a yt-dlp extractor issue rather than a bug in
  this app — updating yt-dlp (`pip install -U yt-dlp`) often resolves it.
