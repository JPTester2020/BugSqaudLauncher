async function disconnect() {
    try {
        const res = await fetch("http://127.0.0.1:9000/api/disconnect");
        if (!res.ok) throw new Error("Failed to disconnect");
        console.log("Disconnected successfully");
    } catch (err) {
        console.error("Error disconnecting:", err);
    }

}



const min = document.getElementById("minimize-button");
const close = document.getElementById("close-button");

if (min) min.onclick = () => window.windowControls.minimize();



if (close) close.onclick = () => window.windowControls.close();

window.addEventListener("beforeunload", () => {
  navigator.sendBeacon("http://127.0.0.1:9000/api/disconnect");
});
