// Pantalla Pedidos: el número de un pedido despliega o recoge sus líneas (CU-013 pasos 3-4).
document.querySelectorAll("[data-desplegar]").forEach((boton) => {
  boton.addEventListener("click", () => {
    const abierto = boton.getAttribute("aria-expanded") === "true";
    boton.setAttribute("aria-expanded", String(!abierto));
    document.querySelectorAll(`[data-lineas="${boton.dataset.desplegar}"]`).forEach((fila) => {
      fila.hidden = abierto;
    });
  });
});
