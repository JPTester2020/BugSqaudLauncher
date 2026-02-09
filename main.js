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



// ===== Kill Game =====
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
  const exeName = "WorldsGame-Win64-Shipping.exe";
  const pids = await findGameProcesses(exeName);

  if (pids.length === 0) return console.log("No running game processes found.");

  // Use Windows taskkill gracefully (no SIGKILL)
  const { exec } = require("child_process");
  pids.forEach(pid => {
    exec(`taskkill /PID ${pid} /T`, (err, stdout, stderr) => {
      if (err) console.error(`Failed to close PID ${pid}:`, err);
      else console.log(`Closed game PID ${pid} gracefully.`);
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
