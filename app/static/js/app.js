// Comportamientos mínimos de la interfaz. Sin dependencias externas.

document.addEventListener("DOMContentLoaded", function () {
  // Cierre manual de los mensajes flash.
  document.querySelectorAll("[data-cerrar-flash]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      boton.closest("[data-flash]").remove();
    });
  });

  // Los avisos de éxito desaparecen solos a los 5 segundos.
  document.querySelectorAll('[data-flash][data-tipo="exito"]').forEach(function (aviso) {
    setTimeout(function () {
      aviso.style.transition = "opacity .3s";
      aviso.style.opacity = "0";
      setTimeout(function () { aviso.remove(); }, 300);
    }, 5000);
  });

  // Menú lateral en pantallas chicas.
  var menu = document.querySelector("[data-menu]");
  var fondo = document.querySelector("[data-fondo-menu]");
  function alternarMenu(abrir) {
    if (!menu) return;
    menu.classList.toggle("-translate-x-full", !abrir);
    if (fondo) fondo.classList.toggle("hidden", !abrir);
  }
  document.querySelectorAll("[data-abrir-menu]").forEach(function (b) {
    b.addEventListener("click", function () { alternarMenu(true); });
  });
  document.querySelectorAll("[data-cerrar-menu]").forEach(function (b) {
    b.addEventListener("click", function () { alternarMenu(false); });
  });
  if (fondo) fondo.addEventListener("click", function () { alternarMenu(false); });

  // Botones − / + de cantidad: ajustan el número y envían el formulario.
  document.querySelectorAll("[data-paso]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      var campo = boton.closest("form").querySelector('input[type="number"]');
      var valor = (parseInt(campo.value, 10) || 0) + parseInt(boton.dataset.paso, 10);
      var minimo = parseInt(campo.min || "1", 10);
      var maximo = campo.max ? parseInt(campo.max, 10) : Infinity;
      campo.value = Math.max(minimo, Math.min(maximo, valor));
      if (boton.hasAttribute("data-enviar")) boton.closest("form").submit();
    });
  });

  // Elegir talla/color en la ficha de producto.
  document.querySelectorAll("[data-elegir-variante]").forEach(function (opcion) {
    opcion.addEventListener("change", function () {
      var form = opcion.closest("form");
      var info = form.querySelector("[data-info-variante]");
      if (info) info.textContent = opcion.dataset.info || "";
      var cantidad = form.querySelector('input[name="cantidad"]');
      if (cantidad) {
        cantidad.max = opcion.dataset.stock;
        if (parseInt(cantidad.value, 10) > parseInt(opcion.dataset.stock, 10)) cantidad.value = opcion.dataset.stock;
      }
      var boton = form.querySelector("[data-boton-agregar]");
      if (boton) boton.disabled = false;
    });
  });

  // Pedir confirmación antes de acciones delicadas.
  document.querySelectorAll("form[data-confirmar]").forEach(function (form) {
    form.addEventListener("submit", function (evento) {
      if (!window.confirm(form.dataset.confirmar)) evento.preventDefault();
    });
  });
});
