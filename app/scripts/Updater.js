const { ipcRenderer } = require("electron");

  document.getElementById("update-btn").addEventListener("click", () => {
    ipcRenderer.send("update-app");
    alert("Checking for updates...");
  });