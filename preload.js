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
  toggleFullscreen: () => ipcRenderer.invoke('window-fullscreen'),
});

contextBridge.exposeInMainWorld('gameLibrary', {
  list: () => ipcRenderer.invoke('library:list'),
  save: (kind, item) => ipcRenderer.invoke('library:save', kind, item),
  remove: (kind, id) => ipcRenderer.invoke('library:remove', kind, id),
  browse: executable => ipcRenderer.invoke('library:browse', executable),
  openGitHub: url => ipcRenderer.invoke('library:github', url),
  launch: id => ipcRenderer.invoke('library:launch', id)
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
    ipcRenderer.send("overlay:push-sample", sample),

  onPerformanceSample: (callback) =>
    ipcRenderer.on("overlay:performance-sample", (_e, data) => callback(data)),

  openHeatmap: () =>
    ipcRenderer.invoke("open-heatmap"),
});
