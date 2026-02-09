function openLogs() {
    if (window.debuggerAPI?.openLogs) {
        window.debuggerAPI.openLogs();
    } else {
        console.warn("Not running in Electron");
    }
}
