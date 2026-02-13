const canvas = document.getElementById("thermal");
const ctx = canvas.getContext("2d");
const history = [];
const MAX = canvas.width;

function fpsToColor(fps) {
  const t = Math.min(fps / 120, 1);
  return `hsl(${t * 120}, 100%, 50%)`;
}

function draw() {
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  history.forEach((fps, x) => {
    ctx.fillStyle = fpsToColor(fps);
    ctx.fillRect(x, 0, 1, canvas.height);
  });
}

function updateBubbleGlow(element, percent) {
  if (!element) return;
  const hue = percent * 1.2;
  element.style.boxShadow = `
    0 0 25px hsla(${hue}, 100%, 50%, 0.4),
    inset 0 0 20px rgba(255,255,255,0.05)
  `;
}

let lastFrame = performance.now();
let fps = 0;

function measureFPS() {
  const now = performance.now();
  fps = Math.round(1000 / (now - lastFrame));
  lastFrame = now;
  requestAnimationFrame(measureFPS);
}
requestAnimationFrame(measureFPS);


window.thermalAPI.onPerformanceSample(({ cpu, gpu }) => {
  const displayFPS = localFPS; // measured with requestAnimationFrame
  history.push(displayFPS);
  if (history.length > MAX) history.shift();
  draw();

  document.getElementById("fpsValue").textContent = displayFPS;
  document.getElementById("cpuValue").textContent = cpu + "%";
  document.getElementById("gpuValue").textContent = gpu + "%";

  updateBubbleGlow(document.getElementById("cpuBubble"), cpu);
  updateBubbleGlow(document.getElementById("gpuBubble"), gpu);
});
