window.electronAPI?.onShowRepairPopup(() => {
  const modal = document.getElementById("repair-popup");
  if (!modal) return;

  modal.classList.add("show");

  document.getElementById("open-steam").onclick = () => {
    window.electronAPI.openSteam("steam://rungameid/3708350");
    modal.classList.remove("show");
  };

  document.getElementById("close-popup").onclick =
    () => modal.classList.remove("show");
});
