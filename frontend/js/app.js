const urlInput = document.getElementById("url");
const detectBtn = document.getElementById("detect");
const result = document.getElementById("result");

let currentMedia = null;
let pollHandle = null;
let activeDownloadId = null;

function sprocketRow(active) {
    return `<div class="sprocket${active ? " active" : ""}">${"<span></span>".repeat(14)}</div>`;
}

function formatDuration(sec) {
    if (!sec && sec !== 0) return "-";
    const m = Math.floor(sec / 60);
    const s = sec % 60;
    return `${m}:${String(s).padStart(2, "0")}`;
}

detectBtn.addEventListener("click", runDetect);
urlInput.addEventListener("keydown", (e) => { if (e.key === "Enter") runDetect(); });

async function runDetect() {
    const url = urlInput.value.trim();
    if (!url) return;

    stopPolling();
    detectBtn.disabled = true;
    detectBtn.textContent = "Detecting...";
    result.innerHTML = `<div class="card empty">Reading media info...</div>`;

    try {
        currentMedia = await detectMedia(url);
        renderMediaCard(currentMedia);
    } catch (err) {
        result.innerHTML = `<div class="card empty">Couldn't read that URL.<br><span style="color:var(--danger)">${escapeHtml(err.message)}</span></div>`;
    } finally {
        detectBtn.disabled = false;
        detectBtn.textContent = "Detect";
    }
}

function renderMediaCard(media) {
    const qualityOptions = media.qualities.length
        ? media.qualities.map(q =>
            `<option value="${q.format_id}" data-res="${q.resolution}" data-ext="${q.ext}">
                ${q.resolution} · ${q.ext}${q.note ? " · " + escapeHtml(q.note) : ""}
            </option>`).join("")
        : `<option value="">No downloadable formats found</option>`;

    result.innerHTML = `
        <div class="card">
            <div class="media-card">
                ${media.thumbnail ? `<img class="thumb" src="${media.thumbnail}" alt="">` : `<div class="thumb"></div>`}
                <div class="info">
                    <h2>${escapeHtml(media.title || "Untitled")}</h2>
                    <div class="meta-row">
                        <span>${escapeHtml(media.uploader || "Unknown uploader")}</span>
                        <span>${formatDuration(media.duration)}</span>
                    </div>
                    <div class="controls-row">
                        <select id="quality">${qualityOptions}</select>
                        <button id="downloadBtn" ${media.qualities.length === 0 ? "disabled" : ""}>Download</button>
                    </div>
                </div>
            </div>
        </div>
        <div id="progressArea"></div>
    `;

    document.getElementById("downloadBtn").addEventListener("click", beginDownload);
}

async function beginDownload() {
    const select = document.getElementById("quality");
    const opt = select.selectedOptions[0];
    const downloadBtn = document.getElementById("downloadBtn");

    downloadBtn.disabled = true;
    downloadBtn.textContent = "Starting...";

    try {
        const res = await startDownload(
            currentMedia.source_url,
            select.value,
            currentMedia.title,
            opt.dataset.res,
            opt.dataset.ext
        );
        activeDownloadId = res.download_id;
        renderProgressCard({ status: "queued", progress: 0, speed: "-", eta: "-" });
        startPolling();
    } catch (err) {
        downloadBtn.disabled = false;
        downloadBtn.textContent = "Download";
        alert("Couldn't start the download: " + err.message);
    }
}

function renderProgressCard(state) {
    const area = document.getElementById("progressArea");
    if (!area) return;

    const pct = Math.max(0, Math.min(100, state.progress || 0));
    const showCancel = ["queued", "starting", "downloading", "processing"].includes(state.status);

    area.innerHTML = `
        <div class="card progress-card">
            ${sprocketRow(state.status === "downloading")}
            <div class="progress-head">
                <strong>${escapeHtml(state.title || currentMedia.title || "Download")}</strong>
                <span class="status-pill ${state.status}">${state.status}</span>
            </div>
            <div class="bar-track"><div class="bar-fill" style="width:${pct}%"></div></div>
            <div class="progress-stats">
                <span>${pct.toFixed(0)}%</span>
                <span>${escapeHtml(state.speed || "-")}</span>
                <span>ETA ${escapeHtml(state.eta || "-")}</span>
            </div>
            ${state.status === "error" ? `<div class="error-text">${escapeHtml(state.error_message || "Something went wrong.")}</div>` : ""}
            ${state.status === "finished" ? `<div class="hint">Saved to your local downloads folder.</div>` : ""}
            ${showCancel ? `<div class="progress-actions"><button class="secondary" id="cancelBtn">Cancel</button></div>` : ""}
        </div>
    `;

    const cancelBtn = document.getElementById("cancelBtn");
    if (cancelBtn) {
        cancelBtn.addEventListener("click", async () => {
            cancelBtn.disabled = true;
            cancelBtn.textContent = "Cancelling...";
            try { await cancelDownload(activeDownloadId); } catch (_) { /* ignore */ }
        });
    }
}

function startPolling() {
    stopPolling();
    pollHandle = setInterval(async () => {
        if (!activeDownloadId) return;
        try {
            const state = await getProgressFor(activeDownloadId);
            renderProgressCard(state);
            if (["finished", "error", "cancelled"].includes(state.status)) {
                stopPolling();
                refreshStats();
            }
        } catch (_) {
            // Download finished and was cleared from the in-memory map before
            // this poll fired — treat that as done rather than an error.
            stopPolling();
        }
    }, 1000);
}

function stopPolling() {
    if (pollHandle) clearInterval(pollHandle);
    pollHandle = null;
}

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
}

async function refreshStats() {
    try {
        const stats = await getStats();
        document.getElementById("statTotal").textContent = stats.downloads;
        document.getElementById("statQueue").textContent = stats.queue;
        document.getElementById("statDone").textContent = stats.completed;
    } catch (_) { /* backend not reachable yet */ }
}

refreshStats();
setInterval(refreshStats, 5000);
