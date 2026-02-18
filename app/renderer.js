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



async function connnect() {
    try {
        const res = await fetch("http://127.0.0.1:9000/api/connect");
        if (!res.ok) throw new Error("Failed to connect");
        console.log("Connected successfully");
    } catch (err) {
        console.error("Error connecting:", err);
    }
}

connnect();
