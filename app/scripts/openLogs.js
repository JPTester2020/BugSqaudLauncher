document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("open-logs");
  if (!btn) return;

  btn.addEventListener("click", () => {
    window.debuggerAPI.openLogs();
  });
});
