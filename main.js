const { app, BrowserWindow, ipcMain, shell } = require("electron");
const path = require("path");
const fs = require("fs");
const vdf = require("vdf");
const ps = require("ps-node");
const treeKill = require("tree-kill");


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

// Window controls
ipcMain.on("window-minimize", () => {
  if (mainWindow) mainWindow.minimize();
});

ipcMain.on("window-close", () => {
  app.quit();
});

// Kill the game when launcher quits
app.on("before-quit", async (event) => {
  await killGame();
});


async function findGameProcesses(exeName) {
  return new Promise((resolve, reject) => {
    ps.lookup({ command: exeName }, (err, resultList) => {
      if (err) return reject(err);
      const pids = resultList.map(p => p.pid);
      resolve(pids);
    });
  });
}

async function killGame() {
  const pids = await findGameProcesses("example.exe"); // Replace with actual game executable name when we fix the EAC issue 
  pids.forEach(pid => {
    treeKill(pid, "SIGKILL", err => {
      if (err) console.error("Failed to kill PID", pid, err);
      else console.log("Killed game PID:", pid);
    });
  });
}

// IPC to allow renderer/preload to call killGame
ipcMain.handle("kill-game", async () => {
  await killGame();
  return true;
});

// ===== App lifecycle =====
app.whenReady().then(createWindow);

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") app.quit();
});
