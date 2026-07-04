(async function loadSettings() {
    const el = document.getElementById("downloadFolder");
    try {
        const settings = await getSettings();
        el.textContent = settings.download_folder;
    } catch (err) {
        el.textContent = "Couldn't reach the backend — make sure uvicorn is running.";
    }
})();
