// ==============================
// Imports
// ==============================
const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");

const vdf = require("vdf");
const psList = require("ps-list").default || require("ps-list");
const treeKill = require("tree-kill");

const { autoUpdater } = require("electron-updater");
const log = require("electron-log");


// ==============================
// Auto Updater / Logging
// ==============================
log.transports.file.level = "info";
autoUpdater.logger = log;


// ==============================
// Globals
// ==============================
let mainWindow = null;
let heatMapWindow = null;
let debuggerWindow = null;


// ==============================
// Steam / Game Helpers
// ==============================
function findGamePath(appId, gameFolderName) {
  const steamPath = "C:\\Program Files (x86)\\Steam";
  const libraryFile = path.join(steamPath, "steamapps", "libraryfolders.vdf");

  if (!fs.existsSync(libraryFile)) return null;

  const libraries = vdf.parse(
    fs.readFileSync(libraryFile, "utf8")
  ).libraryfolders;

  for (const lib of Object.values(libraries)) {
    if (!lib.path) continue;

    const gamePath = path.join(
      lib.path,
      "steamapps",
      "common",
      gameFolderName
    );

    if (fs.existsSync(gamePath)) {
      return gamePath;
    }
  }

  return null;
}

const GAME_APP_ID = 3708350;
const GAME_FOLDER = "WTF Waifu Tactical Force Playtest";

const gamePath = findGamePath(GAME_APP_ID, GAME_FOLDER);
const eacPath = gamePath
  ? path.join(gamePath, "EasyAntiCheat")
  : null;

function hasValidGameFiles() {
  return !!eacPath && fs.existsSync(eacPath);
}


// ==============================
// Window Creation
// ==============================
function createMainWindow() {
  mainWindow = new BrowserWindow({
    width: 1100,
    height: 650,
    minWidth: 1000,
    minHeight: 600,
    resizable: false,
    frame: false,
    backgroundColor: "#424242",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      devTools: true
    }
  });

  mainWindow.loadFile(path.join(__dirname, "app", "index.html"));
  mainWindow.webContents.openDevTools();

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

function createHeatMapWindow() {
  heatMapWindow = new BrowserWindow({
    width: 420,
    height: 140,
    transparent: true,
    frame: false,
    alwaysOnTop: true,
    focusable: false,
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });
  heatMapWindow.setPosition(10, 10);
  heatMapWindow.show();

  heatMapWindow.loadFile(
    path.join(__dirname, "app", "pages", "heatmap", "index.html")
  );

  heatMapWindow.setIgnoreMouseEvents(true);
}

function createDebuggerWindow() {
  if (debuggerWindow) {
    debuggerWindow.focus();
    return;
  }

  debuggerWindow = new BrowserWindow({
    width: 900,
    height: 600,
    minWidth: 700,
    minHeight: 500,
    title: "Debugger",
    backgroundColor: "#0e1117",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false,
      devTools: true
    }
  });

  debuggerWindow.loadFile(
    path.join(__dirname, "app", "pages", "debugger", "index.html")
  );

  debuggerWindow.on("closed", () => {
    debuggerWindow = null;
  });
}


// ==============================
// IPC — Game Launch
// ==============================
ipcMain.on("launch-game", () => {
  if (!mainWindow) return;

  if (hasValidGameFiles()) {
    shell.openExternal(`steam://run/${GAME_APP_ID}//open=true`);
  } else {
    mainWindow.webContents.send("show-repair-popup");
  }
});


// ==============================
// IPC — Windows
// ==============================
ipcMain.on("window-minimize", () => {
  mainWindow?.minimize();
});

ipcMain.on("window-close", () => {
  app.quit();
});

ipcMain.handle("open-logs", () => {
  createDebuggerWindow();
});


// ==============================
// IPC — Thermal Map
// ==============================
ipcMain.on("fps-sample", (_, sample) => {
  heatMapWindow?.webContents.send("fps-sample", sample);
});


// ==============================
// IPC — Process Management
// ==============================
ipcMain.handle("find-process", async (_, processName) => {
  const processes = await psList();

  return processes
    .filter(p =>
      p.name?.toLowerCase().includes(processName.toLowerCase())
    )
    .map(p => p.pid);
});

ipcMain.handle("kill-process", async (_, pid) => {
  return new Promise((resolve, reject) => {
    treeKill(pid, "SIGKILL", (err) => {
      if (err) return reject(err);
      resolve(true);
    });
  });
});


// ==============================
// App Lifecycle
// ==============================
app.whenReady().then(async () => {
  createMainWindow();
  createHeatMapWindow();

  await autoUpdater.checkForUpdatesAndNotify();
});

app.on("before-quit", async () => {
  // keep this EAC-safe (no forced injection shutdown)
  // await killGame(); // if implemented elsewhere
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});


// ==============================
// Auto Updater
// ==============================
ipcMain.on("update-app", () => {
  autoUpdater.checkForUpdates();
});

autoUpdater.on("update-downloaded", () => {
  autoUpdater.quitAndInstall();
});
