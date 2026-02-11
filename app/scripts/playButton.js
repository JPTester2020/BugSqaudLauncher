const playBtn = document.getElementById("play-button");

if (playBtn) {
  playBtn.onclick = () => {
    playBtn.textContent = "Launching...";
    playBtn.disabled = true;

    try { window.launcher.playGame?.(); }
    catch (e) {
      console.error("Failed to launch game:", e);
      playBtn.textContent = "Play";
      playBtn.disabled = false;
    }


    setTimeout(() => {
      playBtn.textContent = "Play";
      playBtn.disabled = false;
    }, 5000);
  };
}
