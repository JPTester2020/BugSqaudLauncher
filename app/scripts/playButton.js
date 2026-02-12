const playBtn = document.getElementById("play-button");
const GAME_EXE = "WorldsGame-Win64-Shipping.exe";
const POLL_INTERVAL = 5000;

let pollTimer = null;
let isBusy = false; // prevents state flicker during launch/close

if (!playBtn) {
  console.warn("Play button not found.");
}

// ------------------------------
// Process Helpers
// ------------------------------

async function getGamePids() {
  try {
    return await window.processUtils.findProcess(GAME_EXE);
  } catch (err) {
    console.error("Failed to find process:", err);
    return [];
  }
}

async function isGameRunning() {
  const pids = await getGamePids();
  return pids.length > 0;
}

async function killGame() {
  const pids = await getGamePids();

  for (const pid of pids) {
    try {
      await window.processUtils.killProcess(pid);
    } catch (err) {
      console.error(`Failed to kill PID ${pid}:`, err);
    }
  }
}

// ------------------------------
// UI Helpers
// ------------------------------

function setButtonState(text, disabled = false) {
  playBtn.textContent = text;
  playBtn.disabled = disabled;
}

async function updateButtonState() {
  if (isBusy) return; // don't override active operation

  const running = await isGameRunning();

  if (running) {
    setButtonState("Close");
  } else {
    setButtonState("Play");
  }
}

// ------------------------------
// Polling
// ------------------------------

function startPolling() {
  if (pollTimer) return; // prevent duplicate intervals

  pollTimer = setInterval(updateButtonState, POLL_INTERVAL);
}

function stopPolling() {
  if (pollTimer) {
    clearInterval(pollTimer);
    pollTimer = null;
  }
}

// ------------------------------
// Click Handler
// ------------------------------

async function handlePlayClick() {
  if (isBusy) return;
  isBusy = true;

  try {
    const running = await isGameRunning();

    if (running) {
      setButtonState("Closing...", true);
      await killGame();
    } else {
      setButtonState("Launching...", true);
      await window.launcher.playGame?.();

      // Give it time to spawn
      await new Promise(r => setTimeout(r, 2000));
    }
  } catch (err) {
    console.error("Play/Close error:", err);
  }

  isBusy = false;
  await updateButtonState();
}

// ------------------------------
// Init
// ------------------------------

if (playBtn) {
  playBtn.addEventListener("click", handlePlayClick);
  updateButtonState();
  startPolling();
}

// Optional: stop polling if window unloads
window.addEventListener("beforeunload", stopPolling);
