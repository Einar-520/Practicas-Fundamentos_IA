/* LogiMex IA · comportamiento de la interfaz (sin librerías externas). */
(() => {
  "use strict";

  const $ = (selector, raiz = document) => raiz.querySelector(selector);
  const $$ = (selector, raiz = document) => Array.from(raiz.querySelectorAll(selector));
  const token = $('meta[name="csrf-token"]').content;
  const fmt = (valor, cifras = 1) => Number(valor).toLocaleString("es-MX", { minimumFractionDigits: cifras, maximumFractionDigits: cifras });
  const pct = (valor, cifras = 1) => `${fmt(valor * 100, cifras)} %`;

  async function api(url, datos) {
    const opciones = datos === undefined ? {} : {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": token },
      body: JSON.stringify(datos),
    };
    let respuesta;
    try {
      respuesta = await fetch(url, { credentials: "same-origin", ...opciones });
    } catch {
      throw new Error("No hay conexión con el servidor.");
    }
    const cuerpo = await respuesta.json().catch(() => ({}));
    if (!respuesta.ok || cuerpo.ok === false) throw new Error(cuerpo.mensaje || `Error ${respuesta.status}`);
    return cuerpo;
  }

  let temporizadorAviso;
  function avisar(mensaje, error = false) {
    const caja = $("#aviso");
    caja.textContent = mensaje;
    caja.classList.toggle("error", error);
    caja.hidden = false;
    clearTimeout(temporizadorAviso);
    temporizadorAviso = setTimeout(() => { caja.hidden = true; }, 4500);
  }

  function escribir(elemento, texto) { if (elemento) elemento.textContent = texto; }

  /* ---------- Barras y anillos (la CSP no permite estilos en línea) ---------- */
  function pintarBarras(raiz = document) {
    requestAnimationFrame(() => {
      $$(".barra[data-pct]", raiz).forEach((barra) => { barra.style.width = `${Math.max(0, Math.min(100, Number(barra.dataset.pct)))}%`; });
      $$(".progreso-anillo[data-pct]", raiz).forEach((anillo) => anillo.style.setProperty("--pct", anillo.dataset.pct));
    });
  }

  /* ---------- Tareas en segundo plano ---------- */
  const consola = {
    caja: $("#consola"), estado: $("#consola-estado"), titulo: $("#consola-titulo"),
    tiempo: $("#consola-tiempo"), registro: $("#consola-registro"), pie: $("#consola-pie"),
  };
  let sondeo = null;
  let recargarAlTerminar = false;
  const ETIQUETAS = { en_curso: "En curso", completada: "Completada", error: "Error" };

  function botonesTarea(ocupado) {
    $$("[data-tarea], [data-tarea-form] button[type=submit]").forEach((boton) => {
      if (ocupado) {
        boton.dataset.estabaDeshabilitado = boton.disabled ? "1" : "";
        boton.disabled = true;
      } else if (boton.dataset.estabaDeshabilitado !== undefined) {
        boton.disabled = boton.dataset.estabaDeshabilitado === "1";
        delete boton.dataset.estabaDeshabilitado;
      }
    });
  }

  function mostrarTarea(tarea) {
    consola.caja.hidden = false;
    consola.estado.className = `consola-estado ${tarea.estado}`;
    consola.estado.textContent = ETIQUETAS[tarea.estado] || tarea.estado;
    consola.titulo.textContent = tarea.nombre;
    consola.tiempo.textContent = `${fmt(tarea.segundos, 1)} s`;
    const abajo = consola.registro.scrollTop + consola.registro.clientHeight >= consola.registro.scrollHeight - 30;
    consola.registro.textContent = tarea.registro.join("\n");
    if (abajo) consola.registro.scrollTop = consola.registro.scrollHeight;
    consola.pie.replaceChildren();
    if (tarea.estado === "completada") {
      const texto = document.createElement("span");
      texto.textContent = recargarAlTerminar ? "Listo. Actualizando resultados…" : "Tarea terminada.";
      const boton = document.createElement("button");
      boton.className = "boton primario";
      boton.type = "button";
      boton.textContent = "Ver resultados";
      boton.addEventListener("click", () => location.reload());
      consola.pie.append(texto, boton);
    } else if (tarea.estado === "error") {
      const texto = document.createElement("span");
      texto.textContent = tarea.error || "La tarea terminó con error.";
      consola.pie.append(texto);
    }
  }

  async function consultarTarea() {
    try {
      const { tarea } = await api("/api/tareas/actual");
      if (!tarea) return detenerSondeo();
      mostrarTarea(tarea);
      if (tarea.estado !== "en_curso") {
        detenerSondeo();
        botonesTarea(false);
        if (tarea.estado === "completada") {
          avisar(`«${tarea.nombre}» terminó en ${fmt(tarea.segundos, 1)} s.`);
          if (recargarAlTerminar) setTimeout(() => location.reload(), 1800);
        } else {
          avisar(tarea.error || "La tarea terminó con error.", true);
        }
      }
    } catch (error) {
      consola.pie.textContent = error.message;
    }
  }

  function iniciarSondeo() {
    detenerSondeo();
    botonesTarea(true);
    consultarTarea();
    sondeo = setInterval(consultarTarea, 1000);
  }
  function detenerSondeo() { if (sondeo) clearInterval(sondeo); sondeo = null; }

  async function lanzarTarea(actividad, extra = {}) {
    try {
      const { tarea } = await api("/api/tareas", { actividad, ...extra });
      recargarAlTerminar = true;
      mostrarTarea(tarea);
      iniciarSondeo();
    } catch (error) {
      avisar(error.message, true);
    }
  }

  document.addEventListener("click", (evento) => {
    const boton = evento.target.closest("[data-tarea]");
    if (boton && !boton.disabled) lanzarTarea(boton.dataset.tarea);
  });
  $$("[data-tarea-form]").forEach((formulario) => {
    formulario.addEventListener("submit", (evento) => {
      evento.preventDefault();
      if (!formulario.reportValidity()) return;
      const datos = Object.fromEntries(new FormData(formulario));
      lanzarTarea(formulario.dataset.tareaForm, datos);
    });
  });
  $("#consola-cerrar").addEventListener("click", () => { consola.caja.hidden = true; });

  api("/api/tareas/actual").then(({ tarea }) => {
    if (tarea && tarea.estado === "en_curso") { recargarAlTerminar = true; iniciarSondeo(); }
  }).catch(() => {});

  /* ---------- Predictor de retrasos ---------- */
  const formulario = $("#form-prediccion");
  if (formulario) {
    let yaCalculado = false;
    let espera;
    $$("[data-par]", formulario).forEach((entrada) => {
      entrada.addEventListener("input", () => {
        const par = document.getElementById(entrada.dataset.par);
        if (entrada.value !== "") par.value = entrada.value;
        if (yaCalculado) { clearTimeout(espera); espera = setTimeout(predecir, 350); }
      });
    });
    $$("[data-ejemplo]", formulario).forEach((chip) => {
      chip.addEventListener("click", () => {
        const ejemplo = JSON.parse(chip.dataset.ejemplo);
        Object.entries(ejemplo).forEach(([variable, valor]) => {
          const campo = document.getElementById(`campo-${variable}`);
          if (!campo) return;
          campo.value = valor;
          document.getElementById(`rango-${variable}`).value = valor;
        });
        predecir();
      });
    });
    formulario.addEventListener("submit", (evento) => { evento.preventDefault(); predecir(); });

    async function predecir() {
      const error = $("#error-prediccion");
      const datos = Object.fromEntries(new FormData(formulario));
      try {
        const r = await api("/api/prediccion", datos);
        error.hidden = true;
        yaCalculado = true;
        pintarPrediccion(r);
      } catch (e) {
        error.textContent = e.message;
        error.hidden = false;
      }
    }

    function pintarPrediccion(r) {
      $("#resultado-vacio").hidden = true;
      $("#resultado-lleno").hidden = false;
      const prob = r.rf ? r.rf.probabilidad : r.teorica;
      const retraso = prob >= 0.5;
      const veredicto = $("#veredicto");
      veredicto.className = `veredicto ${retraso ? "retraso" : "tiempo"}`;
      escribir($(".veredicto-etiqueta", veredicto), r.rf ? "Random Forest" : "Regla original (modelo no entrenado)");
      escribir($("#veredicto-texto"), retraso ? "Llegará con retraso" : "Llegará a tiempo");
      escribir($("#veredicto-prob"), pct(prob));
      $("#medidor-barra").style.left = `calc(${(prob * 100).toFixed(2)}% - 2px)`;
      escribir($("#r-votos"), r.rf ? `${Math.round(r.rf.votos * 100)} de 100` : "—");
      escribir($("#r-ajustada"), r.rf ? pct(r.rf.ajustada) : "—");
      if (r.rf) escribir($("#r-ajustada-titulo"), `Ajustada a la proporción real (${pct(r.rf.proporcion, 0)})`);
      escribir($("#r-teorica"), pct(r.teorica));
      escribir($("#r-puntuacion"), fmt(r.puntuacion, 2));
      escribir($("#r-cluster"), r.cluster
        ? `${r.cluster.numero} · ${r.cluster.nombre}${r.cluster.retrasos != null ? ` (${fmt(r.cluster.retrasos, 1)} % con retraso)` : ""}`
        : "—");

      const maximo = Math.max(...r.contribuciones.map((c) => Math.abs(c.aporte)), 0.5);
      const lista = $("#r-aportes");
      lista.replaceChildren(...r.contribuciones.map((c) => {
        const li = document.createElement("li");
        const nombre = document.createElement("span");
        nombre.textContent = c.nombre;
        const pista = document.createElement("span");
        pista.className = "aporte-pista";
        const barra = document.createElement("span");
        barra.className = `aporte-barra ${c.aporte >= 0 ? "sube" : "baja"}`;
        barra.style.width = `${(Math.abs(c.aporte) / maximo) * 50}%`;
        pista.append(barra);
        const valor = document.createElement("b");
        valor.textContent = `${c.aporte >= 0 ? "+" : "−"}${fmt(Math.abs(c.aporte), 2)}`;
        li.append(nombre, pista, valor);
        return li;
      }));

      const acciones = $("#r-acciones");
      acciones.hidden = !r.acciones.length;
      $("ul", acciones).replaceChildren(...r.acciones.map((texto) => {
        const li = document.createElement("li");
        li.textContent = texto;
        return li;
      }));
      const avisos = $("#r-avisos");
      avisos.hidden = !r.avisos.length;
      avisos.textContent = r.avisos.join(" ");
    }
  }

  /* ---------- Lector de código postal (CNN) ---------- */
  const lienzos = $$("canvas[data-lienzo]");
  if (lienzos.length) {
    const contexto = (lienzo) => lienzo.getContext("2d", { willReadFrequently: false });
    const limpiar = (lienzo) => {
      const ctx = contexto(lienzo);
      ctx.fillStyle = "#ffffff";
      ctx.fillRect(0, 0, lienzo.width, lienzo.height);
      lienzo.classList.remove("con-trazo");
      lienzo.dataset.trazo = "";
    };
    const limpiarResultados = () => {
      $$("[data-resultado]").forEach((caja) => caja.replaceChildren());
      $("#codigo-leido").hidden = true;
      $("#error-cnn").hidden = true;
    };

    lienzos.forEach((lienzo) => {
      limpiar(lienzo);
      let dibujando = false;
      let anterior = null;
      const punto = (evento) => {
        const caja = lienzo.getBoundingClientRect();
        return { x: (evento.clientX - caja.left) * (lienzo.width / caja.width), y: (evento.clientY - caja.top) * (lienzo.height / caja.height) };
      };
      lienzo.addEventListener("pointerdown", (evento) => {
        evento.preventDefault();
        if (lienzo.dataset.trazo === "mnist") limpiar(lienzo);
        dibujando = true;
        anterior = punto(evento);
        lienzo.setPointerCapture(evento.pointerId);
        const ctx = contexto(lienzo);
        ctx.fillStyle = "#111";
        ctx.beginPath();
        ctx.arc(anterior.x, anterior.y, 6, 0, Math.PI * 2);
        ctx.fill();
        lienzo.classList.add("con-trazo");
        lienzo.dataset.trazo = "1";
      });
      lienzo.addEventListener("pointermove", (evento) => {
        if (!dibujando) return;
        const actual = punto(evento);
        const ctx = contexto(lienzo);
        ctx.strokeStyle = "#111";
        ctx.lineWidth = 12;
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.beginPath();
        ctx.moveTo(anterior.x, anterior.y);
        ctx.lineTo(actual.x, actual.y);
        ctx.stroke();
        anterior = actual;
      });
      const terminar = () => { dibujando = false; };
      lienzo.addEventListener("pointerup", terminar);
      lienzo.addEventListener("pointercancel", terminar);
    });

    const resultadoCasilla = (indice, r, real) => {
      const caja = $(`[data-resultado="${indice}"]`);
      caja.replaceChildren();
      if (!r) { caja.textContent = "vacía"; return; }
      const vista = document.createElement("img");
      vista.src = r.vista;
      vista.alt = "Dígito procesado a 28 × 28";
      vista.title = "Así lo ve la red (28 × 28)";
      const texto = document.createElement("div");
      const digito = document.createElement("strong");
      digito.textContent = r.digito;
      const confianza = document.createElement("span");
      confianza.textContent = real === undefined ? pct(r.confianza) : `real ${real} · ${pct(r.confianza, 0)}`;
      texto.append(digito, confianza);
      caja.append(vista, texto);
    };

    const mostrarCodigo = (codigo, detalle) => {
      escribir($("#codigo-texto"), codigo);
      escribir($("#codigo-detalle"), detalle);
      $("#codigo-leido").hidden = false;
    };

    $("#limpiar-codigo").addEventListener("click", () => { lienzos.forEach(limpiar); limpiarResultados(); });

    $("#leer-codigo").addEventListener("click", async (evento) => {
      const boton = evento.currentTarget;
      if (!lienzos.some((l) => l.dataset.trazo)) { avisar("Dibuja al menos un dígito.", true); return; }
      boton.classList.add("ocupado");
      try {
        // Las casillas en blanco también se envían: el servidor las devuelve como null.
        const r = await api("/api/cnn/prediccion", { imagenes: lienzos.map((l) => l.toDataURL("image/png")) });
        $("#error-cnn").hidden = true;
        r.resultados.forEach((resultado, i) => resultadoCasilla(i, resultado));
        const leidos = r.resultados.filter(Boolean);
        const media = leidos.reduce((suma, x) => suma + x.confianza, 0) / leidos.length;
        mostrarCodigo(r.codigo, `Confianza media ${pct(media)} · ${leidos.length} de ${r.resultados.length} casillas con dígito`);
      } catch (e) {
        escribir($("#error-cnn"), e.message);
        $("#error-cnn").hidden = false;
      } finally {
        boton.classList.remove("ocupado");
      }
    });
    $("#muestras-mnist").addEventListener("click", async (evento) => {
      const boton = evento.currentTarget;
      boton.classList.add("ocupado");
      try {
        const r = await api("/api/cnn/muestras");
        limpiarResultados();
        await Promise.all(r.resultados.map((resultado, i) => new Promise((listo) => {
          const imagen = new Image();
          imagen.onload = () => {
            const ctx = contexto(lienzos[i]);
            ctx.imageSmoothingEnabled = false;
            ctx.drawImage(imagen, 0, 0, lienzos[i].width, lienzos[i].height);
            lienzos[i].classList.add("con-trazo");
            lienzos[i].dataset.trazo = "mnist";
            listo();
          };
          imagen.onerror = listo;
          imagen.src = resultado.vista;
        })));
        r.resultados.forEach((resultado, i) => resultadoCasilla(i, resultado, resultado.real));
        const aciertos = r.resultados.filter((x) => x.digito === x.real).length;
        mostrarCodigo(r.codigo, `Real: ${r.real} · ${aciertos} de 5 aciertos`);
      } catch (e) {
        avisar(e.message, true);
      } finally {
        boton.classList.remove("ocupado");
      }
    });
  }

  pintarBarras();
})();
