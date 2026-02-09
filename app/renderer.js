// renderer.js
import "./scripts/index.js";

async function checkProcess() {
  const pids = await window.processUtils.findProcess("WorldsGame-Win64-Shipping.exe");
  console.log("PIDs:", pids);
}

checkProcess();
