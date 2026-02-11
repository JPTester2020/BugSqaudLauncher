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

window.thermalAPI.onSample(({ fps }) => {
  history.push(fps);
  if (history.length > MAX) history.shift();
  draw();
});
