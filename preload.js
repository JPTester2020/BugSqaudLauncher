// ==============================
// Imports
// ==============================
const { contextBridge, ipcRenderer, shell } = require("electron");


// ==============================
// Window Controls
// ==============================
contextBridge.exposeInMainWorld("windowControls", {
  minimize: () => ipcRenderer.send("window-minimize"),
  close: () => ipcRenderer.send("window-close"),
});


// ==============================
// Launcher API
// ==============================
contextBridge.exposeInMainWorld("launcher", {
  playGame: async () => {
    console.log("IPC launch-game invoked");
    return await ipcRenderer.invoke("launch-game");
  },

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


// ==============================
// Electron / System API
// ==============================
contextBridge.exposeInMainWorld("electronAPI", {
  onShowRepairPopup: (callback) =>
    ipcRenderer.on("show-repair-popup", callback),

  openSteam: (url) =>
    shell.openExternal(url),
});


// ==============================
// Debugger API
// ==============================
contextBridge.exposeInMainWorld("debuggerAPI", {
  openLogs: () =>
    ipcRenderer.invoke("open-logs"),
  openHeatmap: () =>
    ipcRenderer.invoke("open-heatmap"),
});

// ==============================
// External Links
// ==============================
contextBridge.exposeInMainWorld("openExternal", (url) => {
  shell.openExternal(url);
});


// ==============================
// Process Utilities
// ==============================
contextBridge.exposeInMainWorld("processUtils", {
  findProcess: (name) =>
    ipcRenderer.invoke("find-process", name),

  killProcess: (pid) =>
    ipcRenderer.invoke("kill-process", pid),
});


// ==============================
// Thermal / FPS Overlay API
// ==============================
contextBridge.exposeInMainWorld("thermalAPI", {
  pushSample: (sample) =>
    ipcRenderer.send("fps-sample", sample),

  onSample: (callback) =>
    ipcRenderer.on("fps-sample", (_event, data) => callback(data)),
});
