const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const vdf = require("vdf");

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

const { killGame } = require("./gameManager");

// Kill the game when launcher quits
app.on("before-quit", async (event) => {
  await killGame();
});


// ===== App lifecycle =====
app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
