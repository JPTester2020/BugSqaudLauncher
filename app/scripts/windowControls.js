const min = document.getElementById("minimize-button");
const close = document.getElementById("close-button");

if (min) min.onclick = () => window.windowControls.minimize();
if (close) close.onclick = () => window.windowControls.close();
