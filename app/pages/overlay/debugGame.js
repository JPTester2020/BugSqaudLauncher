const canvas = document.getElementById("thermal");
const ctx = canvas.getContext("2d");

const history = [];
const MAX = canvas.width;

// -------------------------
// Helpers
// -------------------------

function clamp(val, min, max) {
  return Math.max(min, Math.min(val, max));
}

function fpsToColor(fps) {
  const normalized = clamp(fps / 120, 0, 1);
  return `hsl(${normalized * 120}, 100%, 50%)`;
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);

  for (let x = 0; x < history.length; x++) {
    ctx.fillStyle = fpsToColor(history[x]);
    ctx.fillRect(x, 0, 1, canvas.height);
  }
}

function updateBubbleGlow(element, percent) {
  if (!element) return;

  const safe = clamp(percent, 0, 100);

  // 0% = green (120), 100% = red (0)
  const hue = 120 - (safe * 1.2);

  element.style.boxShadow = `
    0 0 25px hsla(${hue}, 100%, 50%, 0.6),
    0 0 60px hsla(${hue}, 100%, 50%, 0.25),
    inset 0 0 20px rgba(255,255,255,0.05)
  `;

  element.style.transition = "box-shadow 0.4s ease";
}

// -------------------------
// Stable Overlay FPS
// -------------------------

let lastFrame = performance.now();
let frameCount = 0;
let overlayFPS = 0;

function measureFPS() {
  const now = performance.now();
  frameCount++;

  if (now - lastFrame >= 1000) {
    overlayFPS = frameCount;
    frameCount = 0;
    lastFrame = now;
  }

  requestAnimationFrame(measureFPS);
}

requestAnimationFrame(measureFPS);

// -------------------------
// Fetch From Python API
// -------------------------

async function fetchStats() {
  try {
    const res = await fetch("http://127.0.0.1:5000/stats");
    if (!res.ok) throw new Error("Server not ready");

    const data = await res.json();

    // CPU usage
    const cpu = data.cpu_usage ?? 0;

    // Memory usage %
    const ram =
      data.memory_used && data.memory_total
        ? (data.memory_used / data.memory_total) * 100
        : 0;

    // GPU load %
    let gpuLoad = 0;
    if (data.gpu_info && data.gpu_info.length > 0) {
      // Convert fractional load to percentage
      const gpuLoads = data.gpu_info.map(g => (g.load ?? 0) * 100);
      gpuLoad =
        gpuLoads.reduce((acc, val) => acc + val, 0) / gpuLoads.length;
    }

    updateUI(cpu, gpuLoad);
  } catch (err) {
    console.log("Waiting for Python stats server...");
  }
}

let smoothCPU = 0;
let smoothGPU = 0;

function updateUI(cpu, gpu) {
  // Smooth interpolation
  smoothCPU += (cpu - smoothCPU) * 0.15;
  smoothGPU += (gpu - smoothGPU) * 0.15;

  history.push(overlayFPS);
  if (history.length > MAX) history.shift();

  draw();

  document.getElementById("fpsValue").textContent = overlayFPS;
  document.getElementById("cpuValue").textContent = smoothCPU.toFixed(0) + "%";
  document.getElementById("gpuValue").textContent = smoothGPU.toFixed(0) + "%";

  updateBubbleGlow(document.getElementById("cpuBubble"), smoothCPU);
  updateBubbleGlow(document.getElementById("gpuBubble"), smoothGPU);
}


// Poll Python once per second (low overhead)
setInterval(fetchStats, 1000);
fetchStats();
