// gameManager.js
const ps = require("ps-node");
const treeKill = require("tree-kill");

let trackedPIDs = [];

// Find all running processes by game exe name
function findGameProcesses(exeName) {
  return new Promise((resolve, reject) => {
    ps.lookup({ command: exeName }, (err, resultList) => {
      if (err) return reject(err);
      const pids = resultList.map(p => p.pid);
      resolve(pids);
    });
  });
}

// Kill all tracked game processes (including child processes)
async function killGame() {
  try {
    const pids = await findGameProcesses("WTFWaifuTacticalForce.exe"); // replace with actual exe name
    if (!pids.length) return;

    trackedPIDs = pids;

    trackedPIDs.forEach(pid => {
      treeKill(pid, "SIGKILL", err => {
        if (err) console.error("Failed to kill PID", pid, err);
        else console.log("Killed game PID:", pid);
      });
    });

    trackedPIDs = [];
  } catch (err) {
    console.error("Error killing game:", err);
  }
}

// Optional: watch for game exit
function watchGame(onExit, intervalMs = 3000) {
  const poll = setInterval(async () => {
    const pids = await findGameProcesses("WTFWaifuTacticalForce.exe");
    if (!pids.length) {
      clearInterval(poll);
      trackedPIDs = [];
      onExit();
    }
  }, intervalMs);
  return poll;
}

module.exports = { findGameProcesses, killGame, watchGame };
