document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (button?.id.startsWith("show-")) {
    const dialog = document.getElementById(button.id.slice(5));
    dialog.showModal();
    dialog.scrollTop = 0;
  }
  if (button?.classList.contains("close")) button.closest("dialog").close();
  if (event.target.tagName === "DIALOG" && event.target === event.currentTarget.activeElement) {
    const bounds = event.target.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) event.target.close();
  }
});
