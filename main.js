const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");

let mainWindow;

// ===== Game paths =====
const gamePath = "C:\\Program Files (x86)\\Steam\\steamapps\\common\\YourGame";
const eacFile = path.join(gamePath, "EasyAntiCheat", "EasyAntiCheat.sys");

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

// Window controls
ipcMain.on("window-minimize", () => {
  if (mainWindow) mainWindow.minimize();
});

ipcMain.on("window-close", () => {
  app.quit();
});

// ===== App lifecycle =====
app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
