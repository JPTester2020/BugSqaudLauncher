import { showToast } from "./toast.js";

document.querySelectorAll(".graphics-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".graphics-btn").forEach(b => {
      b.classList.remove("active");
      b.setAttribute("aria-selected","false");
    });

    btn.classList.add("active");
    btn.setAttribute("aria-selected","true");

    const val = btn.dataset.value;
    showToast(`Graphics set to ${btn.textContent}`);
    window.launcher.setGraphics?.(val);
  });
});
