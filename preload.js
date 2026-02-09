// preload.js
const { contextBridge, ipcRenderer, shell } = require("electron");

// Expose functions to renderer
contextBridge.exposeInMainWorld("gameControl", {
  killGame: async () => await ipcRenderer.invoke("kill-game")
});
/* ======================
   Window Controls
====================== */
contextBridge.exposeInMainWorld("windowControls", {
  minimize: () => ipcRenderer.send("window-minimize"),
  close: () => ipcRenderer.send("window-close"),
});

/* ======================
   Launcher API
====================== */
contextBridge.exposeInMainWorld("launcher", {
  playGame: () => ipcRenderer.send("launch-game"),

  addGame: (source) =>
    ipcRenderer.send("add-game", source),

  addGameFile: (filePath) =>
    ipcRenderer.send("add-game-file", filePath),

  setGraphics: (value) =>
    ipcRenderer.send("set-graphics", value),

  verifyFiles: () =>
    ipcRenderer.send("verify-files"),

  onGameLaunch: (callback) =>
    ipcRenderer.on("game-launch-result", (_e, data) => callback(data)),
});

/* ======================
   Electron / System API
====================== */
contextBridge.exposeInMainWorld("electronAPI", {
  onShowRepairPopup: (callback) =>
    ipcRenderer.on("show-repair-popup", () => callback()),

  openSteam: (url) => shell.openExternal(url),
});

contextBridge.exposeInMainWorld("debuggerAPI", {
    openLogs: () => ipcRenderer.invoke("open-logs")
});

contextBridge.exposeInMainWorld("openExternal", url => {
  shell.openExternal(url);
});

contextBridge.exposeInMainWorld("processUtils", {
  findProcess: (name) => ipcRenderer.invoke("find-process", name),
  killProcess: (pid) => ipcRenderer.invoke("kill-process", pid)
});