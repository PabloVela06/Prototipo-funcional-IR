// Diálogos nativos (<dialog>): abrir con [data-abrir="id"], cerrar con [data-cerrar].
// Un diálogo con data-abierto="true" llega abierto desde el servidor (p. ej. con un error).
document.querySelectorAll("[data-abrir]").forEach((boton) => {
  boton.addEventListener("click", () => {
    document.getElementById(boton.dataset.abrir).showModal();
  });
});

document.querySelectorAll("[data-cerrar]").forEach((boton) => {
  boton.addEventListener("click", () => boton.closest("dialog").close());
});

document.querySelectorAll("dialog").forEach((dialogo) => {
  // Al cerrar sin guardar, el formulario vuelve a su estado inicial.
  dialogo.addEventListener("close", () => dialogo.querySelector("form")?.reset());
});

document.querySelectorAll('dialog[data-abierto="true"]').forEach((dialogo) => dialogo.showModal());
