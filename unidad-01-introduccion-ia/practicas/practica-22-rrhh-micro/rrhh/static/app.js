// RRHH Micro: comportamiento mínimo. La aplicación funciona igual sin JavaScript;
// esto solo pide confirmación antes de acciones delicadas y envía los filtros al cambiar.
"use strict";

document.addEventListener("submit", (evento) => {
  const mensaje = evento.target.dataset.confirmar;
  if (mensaje && !window.confirm(mensaje)) {
    evento.preventDefault();
  }
});

document.addEventListener("change", (evento) => {
  if (evento.target.matches("select[data-autoenviar]")) {
    const formulario = evento.target.form;
    const pagina = formulario.querySelector("input[name=pagina]");
    if (pagina) pagina.remove();
    formulario.requestSubmit();
  }
});
