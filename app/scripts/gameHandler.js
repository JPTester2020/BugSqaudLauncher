document.getElementById("close-game").onclick = async () => {
  await window.gameControl.killGame();
  alert("Game closed!");
};
