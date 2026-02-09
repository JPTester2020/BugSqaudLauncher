const btn = document.getElementById("close-game");

btn.onclick = async () => {
    await window.gameControl.killGame();
    alert("Game closed!");
};
