const historyList = document.getElementById("historyList");
const searchBox = document.getElementById("searchBox");

let searchDebounce = null;
searchBox.addEventListener("input", () => {
    clearTimeout(searchDebounce);
    searchDebounce = setTimeout(() => loadHistory(searchBox.value.trim()), 250);
});

function escapeHtml(str) {
    const div = document.createElement("div");
    div.textContent = str == null ? "" : String(str);
    return div.innerHTML;
}

function formatDate(iso) {
    if (!iso) return "-";
    const d = new Date(iso + (iso.endsWith("Z") ? "" : "Z"));
    return d.toLocaleString();
}

async function loadHistory(query = "") {
    try {
        const items = await getHistory(query);
        renderHistory(items);
    } catch (err) {
        historyList.innerHTML = `<div class="card empty">Couldn't load history. Is the backend running?</div>`;
    }
}

function renderHistory(items) {
    if (!items.length) {
        historyList.innerHTML = `<div class="card empty">No downloads yet — start one from the Download tab.</div>`;
        return;
    }

    historyList.innerHTML = items.map(item => `
        <div class="history-row" data-id="${item.id}">
            <div class="info">
                <h3>${escapeHtml(item.title || "Untitled")}</h3>
                <div class="sub">${item.resolution} · ${item.ext} · ${formatDate(item.created_at)}</div>
            </div>
            <span class="status-pill ${item.status}">${item.status}</span>
            <div class="actions">
                <button class="danger-outline" data-action="delete" data-id="${item.id}">Remove</button>
            </div>
        </div>
    `).join("");

    historyList.querySelectorAll('[data-action="delete"]').forEach(btn => {
        btn.addEventListener("click", async () => {
            const id = btn.dataset.id;
            btn.disabled = true;
            btn.textContent = "Removing...";
            try {
                await deleteHistoryItem(id, false);
                loadHistory(searchBox.value.trim());
            } catch (err) {
                btn.disabled = false;
                btn.textContent = "Remove";
            }
        });
    });
}

loadHistory();
