import "./scripts/index.js";

async function checkAndKillProcess() {
  // Find the processes first
  const pids = await window.processUtils.findProcess("WorldsGame-Win64-Shipping.exe");
  console.log("PIDs:", pids);

  if (!pids.length) {
    console.log("No process found.");
    return;
  }

  // Take the first one for testing
  const pidToKill = pids[0];

  try {
    await window.processUtils.killProcess(pidToKill);
    console.log(`Process ${pidToKill} killed successfully.`);
  } catch (err) {
    console.error(`Failed to kill process ${pidToKill}:`, err);
  }
}

// Run it
checkAndKillProcess();
