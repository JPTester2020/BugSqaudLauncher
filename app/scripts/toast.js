export function showToast(text) {
  const container = document.getElementById("toast-container");
  if (!container) return;

  const t = document.createElement("div");
  t.className = "toast";
  t.textContent = text;
  container.appendChild(t);

  setTimeout(() => t.remove(), 3500);
}
