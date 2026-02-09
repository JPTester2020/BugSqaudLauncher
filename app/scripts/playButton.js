const playBtn = document.getElementById("play-button");

if (playBtn) {
  playBtn.onclick = () => {
    playBtn.textContent = "Launching...";
    playBtn.disabled = true;

    window.launcher.playGame?.();

    setTimeout(() => {
      playBtn.textContent = "Play";
      playBtn.disabled = false;
    }, 5000);
  };
}
