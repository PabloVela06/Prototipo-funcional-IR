// Formularios con [data-autoenvio]: se envían al salir del campo con un valor cambiado.
// Con Enter se envían ellos solos (envío implícito), así que no se duplica el envío.
document.querySelectorAll("form[data-autoenvio] input:not([type=hidden])").forEach((campo) => {
  campo.addEventListener("keydown", (e) => {
    if (e.key === "Enter") campo.dataset.enviando = "1";
  });
  campo.addEventListener("change", () => {
    if (campo.dataset.enviando !== "1") campo.form.requestSubmit();
  });
});
