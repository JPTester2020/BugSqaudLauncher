document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("open-heatmap");
  if (!btn) return;
  
  btn.addEventListener("click", () => {
    window.debuggerAPI.openHeatmap();
  });
});