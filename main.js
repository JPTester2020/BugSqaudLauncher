// ==============================
// Imports
// ==============================
const { app, BrowserWindow, ipcMain, shell, screen, dialog} = require("electron");
const { GameLibrary, githubRepository } = require('./game-library');
const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");
const WinReg = require("winreg");

const vdf = require("vdf");
const psList = require("ps-list").default || require("ps-list");
const treeKill = require("tree-kill");

const { autoUpdater } = require("electron-updater");
const log = require("electron-log");
const { connect } = require("http2");

let pyProcess;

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

function getSteamPath() {
  return new Promise((resolve, reject) => {
    try {
      const regKey = new WinReg({
        hive: WinReg.HKCU,
        key: "\\Software\\Valve\\Steam"
      });

      regKey.get("SteamPath", (err, item) => {
        if (err) {
          console.error("[Steam] Failed to read registry:", err);
          return reject(new Error("Steam registry key not found."));
        }

        if (!item || !item.value) {
          return reject(new Error("SteamPath registry value missing."));
        }

        resolve(item.value);
      });

    } catch (err) {
      console.error("[Steam] Registry access error:", err);
      reject(err);
    }
  });
}

async function findGamePath(appId, gameFolderName) {
  try {
    const steamPath = await getSteamPath();

    if (!steamPath || !fs.existsSync(steamPath)) {
      console.error("[Steam] Invalid Steam path:", steamPath);
      return null;
    }

    const libraryFile = path.join(steamPath, "steamapps", "libraryfolders.vdf");

    if (!fs.existsSync(libraryFile)) {
      console.error("[Steam] libraryfolders.vdf not found.");
      return null;
    }

    let libraries;

    try {
      const raw = fs.readFileSync(libraryFile, "utf8");
      libraries = vdf.parse(raw)?.libraryfolders;
    } catch (parseErr) {
      console.error("[Steam] Failed to parse libraryfolders.vdf:", parseErr);
      return null;
    }

    if (!libraries) {
      console.error("[Steam] No library folders found in VDF.");
      return null;
    }

    for (const lib of Object.values(libraries)) {
      if (!lib?.path) continue;

      const gamePath = path.join(
        lib.path,
        "steamapps",
        "common",
        gameFolderName
      );

      if (fs.existsSync(gamePath)) {
        console.log("[Steam] Game found at:", gamePath);
        return gamePath;
      }
    }

    console.warn("[Steam] Game not found in any library.");
    return null;

  } catch (err) {
    console.error("[Steam] Unexpected error while finding game:", err);
    return null;
  }
}

const GAME_APP_ID = 3708350;
const GAME_FOLDER = "WTF Waifu Tactical Force Playtest";

let gamePath = null;
let eacPath = null;

async function initGamePaths() {
  try {
    gamePath = await findGamePath(GAME_APP_ID, GAME_FOLDER);

    if (!gamePath) {
      console.warn("[Game Init] Game path not found.");
      return false;
    }

    eacPath = path.join(gamePath, "EasyAntiCheat");

    if (!fs.existsSync(eacPath)) {
      console.warn("[Game Init] EasyAntiCheat folder not found.");
      eacPath = null;
    }

    console.log("[Game Init] Initialization complete.");
    return true;

  } catch (err) {
    console.error("[Game Init] Failed to initialize game paths:", err);
    return false;
  }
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
    resizable: true,
    fullscreen: true,
    frame: false,
    backgroundColor: "#424242",
    webPreferences: {
      preload: path.join(__dirname, "preload.js"),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  mainWindow.loadFile(path.join(__dirname, "app", "index.html"));
  mainWindow.webContents.on('before-input-event', (event, input) => {
    if (input.type !== 'keyDown') return;
    if (input.key === 'F11' || (input.key === 'Escape' && mainWindow.isFullScreen())) {
      event.preventDefault();
      mainWindow.setFullScreen(input.key === 'Escape' ? false : !mainWindow.isFullScreen());
    }
  });

  mainWindow.on("closed", () => {
    mainWindow = null;
  });
}


function createHeatMapWindow() {
  const { width, height } = screen.getPrimaryDisplay().workAreaSize;

  heatMapWindow = new BrowserWindow({
    width: width,
    height: height,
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
  heatMapWindow.show();

  heatMapWindow.loadFile(
    path.join(__dirname, "app", "pages", "overlay", "index.html")
  );

  heatMapWindow.setIgnoreMouseEvents(true);

  heatMapWindow.webContents.on("did-finish-load", () => {
  console.log("Overlay ready - using Python stats API");
});
}

function debugLog(level, message, meta = null) {
  const timestamp = new Date().toISOString();

  const log = {
    timestamp,
    level,
    message,
    meta
  };

  // Console output
  if (level === "error") console.error(`[${timestamp}]`, message, meta || "");
  else if (level === "warn") console.warn(`[${timestamp}]`, message, meta || "");
  else console.log(`[${timestamp}]`, message, meta || "");

  // Send to renderer debugger (if available)
  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send("debug-log", log);
  }
}


// ==============================
// IPC — Game Launch
// ==============================
ipcMain.handle("launch-game", async () => {
  debugLog("info", "Launch request received.");

  try {
    if (!mainWindow || mainWindow.isDestroyed()) {
      debugLog("warn", "Launch aborted: mainWindow unavailable.");
      return { success: false, reason: "window-unavailable" };
    }

    debugLog("info", "Searching for game path...", {
      appId: GAME_APP_ID,
      folder: GAME_FOLDER
    });

    const gamePath = await findGamePath(GAME_APP_ID, GAME_FOLDER);

    debugLog("info", "Game path result:", gamePath);

    if (!gamePath) {
      debugLog("warn", "Game path not found.");
      mainWindow.webContents.send("show-repair-popup");
      return { success: false, reason: "game-not-found" };
    }

    const eacPath = path.join(gamePath, "EasyAntiCheat");

    debugLog("info", "Checking EasyAntiCheat path:", eacPath);

    if (!fs.existsSync(eacPath)) {
      debugLog("warn", "EasyAntiCheat folder missing.");
      mainWindow.webContents.send("show-repair-popup");
      return { success: false, reason: "eac-missing" };
    }

    debugLog("info", "Launching Steam protocol...");

    try {
      await shell.openExternal(`steam://run/${GAME_APP_ID}//open=true`);
      debugLog("info", "Steam launch command sent successfully.");
      return { success: true };
    } catch (err) {
      debugLog("error", "Failed to open Steam protocol.", err);
      return { success: false, reason: "steam-launch-failed" };
    }

  } catch (err) {
    debugLog("error", "Unexpected error during launch.", err);

    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send("show-repair-popup");
    }

    return { success: false, reason: "unexpected-error" };
  }
});




// ==============================
// IPC — Windows
// ==============================
ipcMain.on("window-minimize", () => {
  mainWindow?.minimize();
});

ipcMain.handle('window-fullscreen', () => {
  mainWindow.setFullScreen(!mainWindow.isFullScreen());
  return mainWindow.isFullScreen();
});

const library = () => new GameLibrary(path.join(app.getPath('userData'), 'game-library.json'));
function libraryHandler(channel, handler) {
  ipcMain.handle(channel, async (event, ...args) => {
    try {
      if (event.sender !== mainWindow?.webContents || event.senderFrame !== mainWindow.webContents.mainFrame) throw new Error('Unavailable outside the launcher.');
      return { success: true, data: await handler(...args) };
    } catch (error) {
      return { success: false, error: error.message };
    }
  });
}
libraryHandler('library:list', () => library().read());
libraryHandler('library:save', (kind, item) => library().save(kind, item));
libraryHandler('library:remove', (kind, id) => library().remove(kind, id));
libraryHandler('library:browse', async (executable) => {
  const result = await dialog.showOpenDialog(mainWindow, {
    title: executable ? 'Choose installed game or client executable' : 'Choose game file',
    properties: ['openFile'],
    filters: executable ? [{ name: 'Windows executable', extensions: ['exe'] }] : [{ name: 'Game files', extensions: ['*'] }]
  });
  return result.canceled ? null : result.filePaths[0];
});
libraryHandler('library:github', url => shell.openExternal(`${githubRepository(url)}/releases`));
libraryHandler('library:launch', id => {
  const { executable, args, cwd } = library().launchSpec(id);
  return new Promise((resolve, reject) => {
    const child = spawn(executable, args, { cwd, shell: false, detached: true, stdio: 'ignore' });
    child.once('error', reject);
    child.once('spawn', () => { child.unref(); resolve(true); });
  });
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
ipcMain.on("overlay:push-sample", (_, sample) => {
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

const isDev = !app.isPackaged;

app.whenReady().then(async () => {
  let pyProcess;

  if (isDev) {
    // -------------------------
    // DEV MODE: Run Python script directly
    // -------------------------
    const pythonExe = "python"; // assume Python is on PATH
    const scriptPath = path.join(__dirname, "python", "stats_server.py");

    pyProcess = spawn(pythonExe, [scriptPath], {
      shell: false,
      stdio: "pipe"
    });
  } else {
    // -------------------------
    // PROD MODE: Run bundled Python
    // -------------------------
    const pythonExe = path.join(process.resourcesPath, "python", "python.exe");

    pyProcess = spawn(pythonExe, [], {
      shell: false,
      windowsHide: true,
      stdio: "pipe"
    });
  }

  // -------------------------
  // Common logging
  // -------------------------
  pyProcess.stdout.on("data", (data) =>
    console.log(`[Python] ${data.toString()}`)
  );

  pyProcess.stderr.on("data", (data) =>
    console.error(`[Python Error] ${data.toString()}`)
  );

  pyProcess.on("exit", (code) =>
    console.log(`Python process exited with code ${code}`)
  );
  pyProcess.on('error', error => log.warn('Optional stats server unavailable:', error.message));

  // -------------------------
  // Init app windows
  // -------------------------
  await initGamePaths();
  createMainWindow();
  createHeatMapWindow();

  // Clean up on quit
  app.on("before-quit", () => {
    if (pyProcess && !pyProcess.killed) pyProcess.kill();
  });
});



app.on("before-quit", () => {
  if (pyProcess && !pyProcess.killed) {
    pyProcess.kill();
  }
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
