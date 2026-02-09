const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const vdf = require("vdf");
const psList = require("ps-list").default || require("ps-list");
const treeKill = require("tree-kill");
const { autoUpdater } = require("electron-updater");
const log = require("electron-log");

log.transports.file.level = "info";
autoUpdater.logger = log;

let mainWindow;

function findGamePath(appId, gameFolderName) {
  const steamPath = "C:\\Program Files (x86)\\Steam";
  const libraries = vdf.parse(
    fs.readFileSync(path.join(steamPath, "steamapps/libraryfolders.vdf"), "utf8")
  ).libraryfolders;

  for (const lib of Object.values(libraries)) {
    const gamePath = path.join(lib.path, "steamapps", "common", gameFolderName);
    if (fs.existsSync(gamePath)) return gamePath;
  }
  return null;
}

const gamePath = findGamePath(3708350, "WTF Waifu Tactical Force Playtest");

const eacFile = path.join(gamePath, "EasyAntiCheat");

// ===== Helpers =====
function checkGameFiles() {
  return fs.existsSync(eacFile);
}

// ===== Window =====
function createWindow() {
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
    },
  });

  mainWindow.loadFile(path.join(__dirname, "app", "index.html"));
  mainWindow.webContents.openDevTools();

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}

// ===== IPC =====
ipcMain.on("launch-game", () => {
  if (!mainWindow) return;

  if (checkGameFiles()) {
    shell.openExternal("steam://run/3708350//open=true");
  } else {
    mainWindow.webContents.send("show-repair-popup");
  }
});

let debuggerWindow = null;

ipcMain.handle("open-logs", () => {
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
      devTools: true,
    },
  });

  debuggerWindow.loadFile(
    path.join(__dirname, "app", "pages", "debugger", "index.html")
  );

  debuggerWindow.on("closed", () => {
    debuggerWindow = null;
  });
});

// Window controls
ipcMain.on("window-minimize", () => {
  if (mainWindow) mainWindow.minimize();
});

ipcMain.on("window-close", () => {
  app.quit();
});

// Kill the game gracefully when launcher quits (EAC safe)
app.on("before-quit", async () => {
  await killGame();
});



ipcMain.handle("find-process", async (_, processName) => {
  const processes = await psList(); // <- now works
  return processes
    .filter(p => p.name.toLowerCase().includes(processName.toLowerCase()))
    .map(p => p.pid);
});

ipcMain.handle("kill-process", async (_, pid) => {
  return new Promise((resolve, reject) => {
    treeKill(pid, "SIGKILL", (err) => {
      if (err) {
        console.error(`Failed to kill process ${pid}:`, err);
        return reject(err.message || err);
      }
      console.log(`Process ${pid} killed successfully.`);
      resolve(true);
    });
  });
});

// ===== App lifecycle =====
app.whenReady().then(async () => {
  createWindow();
  await autoUpdater.checkForUpdatesAndNotify();
});


app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});

// Listen for renderer requests to update
ipcMain.on("update-app", () => {
  autoUpdater.checkForUpdates();
});

// When update is downloaded, tell user to restart
autoUpdater.on("update-downloaded", () => {
  autoUpdater.quitAndInstall();
});
