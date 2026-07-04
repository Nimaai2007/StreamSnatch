// Talks to the FastAPI backend. Served from the same origin by default
// (app.py mounts this folder as static files), so a relative base works
// whether you open it via uvicorn's URL or via a separate static server.
const API = window.location.origin.includes("8000")
    ? window.location.origin
    : "http://127.0.0.1:8000";

async function apiPost(path, body) {
    const res = await fetch(API + path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
    });
    if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `Request failed (${res.status})`);
    }
    return res.json();
}

async function apiGet(path) {
    const res = await fetch(API + path);
    if (!res.ok) {
        const detail = await res.json().catch(() => ({}));
        throw new Error(detail.detail || `Request failed (${res.status})`);
    }
    return res.json();
}

async function detectMedia(url) {
    return apiPost("/api/detect", { url });
}

async function startDownload(url, formatId, title, resolution, ext) {
    return apiPost("/api/download", {
        url, format_id: formatId, title, resolution, ext,
    });
}

async function getAllProgress() {
    return apiGet("/api/progress");
}

async function getProgressFor(downloadId) {
    return apiGet(`/api/progress/${downloadId}`);
}

async function cancelDownload(downloadId) {
    const res = await fetch(API + `/api/cancel/${downloadId}`, { method: "POST" });
    return res.json();
}

async function getHistory(query = "") {
    const q = query ? `?q=${encodeURIComponent(query)}` : "";
    return apiGet("/api/history" + q);
}

async function deleteHistoryItem(id, deleteFile = false) {
    const res = await fetch(API + `/api/history/${id}?delete_file=${deleteFile}`, {
        method: "DELETE",
    });
    return res.json();
}

async function getStats() {
    return apiGet("/api/stats");
}

async function getSettings() {
    return apiGet("/api/settings");
}
