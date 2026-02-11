import "./scripts/index.js";

let frames = 0;
let last = performance.now();

function sampleFPS() {
  frames++;
  const now = performance.now();

  if (now - last >= 1000) {
    const fps = frames;
    frames = 0;
    last = now;

    window.thermalAPI.pushSample({
      fps,
      time: Date.now()
    });
  }

  requestAnimationFrame(sampleFPS);
}

sampleFPS();
