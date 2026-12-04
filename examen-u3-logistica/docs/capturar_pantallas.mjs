/**
 * Capturas de pantalla para el manual de usuario (docs/capturas/*.jpg).
 *
 * Usa Chrome o Edge en modo headless mediante el protocolo DevTools, sin
 * dependencias de npm. Requiere la interfaz web activa (python app.py):
 *
 *   node docs/capturar_pantallas.mjs
 *   LOGISTICA_URL=http://127.0.0.1:5310 CHROME="ruta/a/chrome" node docs/capturar_pantallas.mjs
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, rm, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const salida = resolve(dirname(fileURLToPath(import.meta.url)), "capturas");
const base = process.env.LOGISTICA_URL || "http://127.0.0.1:5310";
const navegador = [
  process.env.CHROME,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
].filter(Boolean).find(existsSync);
if (!navegador) throw new Error("No se encontró Chrome ni Edge; define la variable CHROME.");

const ANCHO = 1440;
const ESCALA = 1.5;
const puerto = 9339;
const perfil = join(tmpdir(), "logimex-capturas");
const esperar = (ms) => new Promise((listo) => setTimeout(listo, ms));

const proceso = spawn(navegador, [
  `--remote-debugging-port=${puerto}`, `--user-data-dir=${perfil}`, "--headless=new",
  "--hide-scrollbars", "--no-first-run", "--no-default-browser-check", "--lang=es-MX", "about:blank",
], { stdio: "ignore" });

async function direccionDepuracion() {
  for (let intento = 0; intento < 60; intento += 1) {
    try {
      const paginas = await (await fetch(`http://127.0.0.1:${puerto}/json/list`)).json();
      const pagina = paginas.find((p) => p.type === "page");
      if (pagina) return pagina.webSocketDebuggerUrl;
    } catch { /* Chrome aún no inicia */ }
    await esperar(250);
  }
  throw new Error("Chrome no respondió en el puerto de depuración.");
}

const socket = new WebSocket(await direccionDepuracion());
await new Promise((listo, falla) => { socket.onopen = listo; socket.onerror = falla; });
let consecutivo = 0;
const pendientes = new Map();
socket.onmessage = ({ data }) => {
  const mensaje = JSON.parse(data);
  const pendiente = pendientes.get(mensaje.id);
  if (!pendiente) return;
  pendientes.delete(mensaje.id);
  if (mensaje.error) pendiente.falla(new Error(mensaje.error.message));
  else pendiente.listo(mensaje.result);
};
const cdp = (method, params = {}) => new Promise((listo, falla) => {
  consecutivo += 1;
  pendientes.set(consecutivo, { listo, falla });
  socket.send(JSON.stringify({ id: consecutivo, method, params }));
});

async function evaluar(expresion) {
  const { result, exceptionDetails } = await cdp("Runtime.evaluate", { expression: expresion, awaitPromise: true, returnByValue: true });
  if (exceptionDetails) throw new Error(exceptionDetails.exception?.description || exceptionDetails.text);
  return result.value;
}

async function esperarA(condicion, limite = 30000) {
  const fin = Date.now() + limite;
  while (Date.now() < fin) {
    if (await evaluar(`Boolean(${condicion})`)) return;
    await esperar(150);
  }
  throw new Error(`Tiempo agotado esperando: ${condicion}`);
}

async function vista(ancho, alto, movil = false, escala = ESCALA) {
  await cdp("Emulation.setDeviceMetricsOverride", { width: ancho, height: alto, deviceScaleFactor: escala, mobile: movil });
}

async function imagenesCargadas() {
  await evaluar(`Promise.all([...document.images].map((i) => i.complete ? 0 : new Promise((r) => { i.onload = i.onerror = r; })))`);
}

/** Carga la página con una ventana tan alta como el contenido: todo queda visible para recortar. */
async function ir(ruta, completa = true) {
  await vista(ANCHO, 900);
  await cdp("Page.navigate", { url: base + ruta });
  await esperar(300);
  await esperarA(`document.readyState === "complete"`);
  if (completa) {
    const alto = await evaluar("document.documentElement.scrollHeight");
    await vista(ANCHO, alto);
    await esperar(250);
  }
  await imagenesCargadas();
  await esperar(500);
}

async function rectangulo(selectorInicio, selectorFin = selectorInicio, margen = 16) {
  return evaluar(`(() => {
    const a = document.querySelector(${JSON.stringify(selectorInicio)}).getBoundingClientRect();
    const b = document.querySelector(${JSON.stringify(selectorFin)}).getBoundingClientRect();
    const izquierda = Math.min(a.left, b.left) - ${margen}, arriba = Math.min(a.top, b.top) - ${margen};
    return { x: Math.max(0, izquierda), y: Math.max(0, arriba + scrollY),
             width: Math.max(a.right, b.right) - izquierda + ${margen}, height: Math.max(a.bottom, b.bottom) - arriba + ${margen} };
  })()`);
}

async function capturar(nombre, recorte) {
  const parametros = { format: "jpeg", quality: 92, captureBeyondViewport: true };
  if (recorte) parametros.clip = { ...recorte, scale: 1 };
  const { data } = await cdp("Page.captureScreenshot", parametros);
  await writeFile(join(salida, `${nombre}.jpg`), Buffer.from(data, "base64"));
  console.log("Captura:", nombre);
}

const superior = { x: 0, y: 0, width: ANCHO, height: 900 };
const clic = (selector) => evaluar(`document.querySelector(${JSON.stringify(selector)}).click()`);
const clicEjemplo = (texto) => evaluar(`[...document.querySelectorAll("[data-ejemplo]")].find((b) => b.textContent.includes(${JSON.stringify(texto)})).click()`);

/** Dibuja trazos con eventos reales del ratón (coordenadas de 0 a 140 dentro de la casilla). */
async function dibujar(indice, trazos) {
  const caja = await evaluar(`(() => { const r = document.querySelectorAll("canvas[data-lienzo]")[${indice}].getBoundingClientRect();
    return { x: r.left, y: r.top, escala: r.width / 140 }; })()`);
  const punto = ([x, y]) => ({ x: caja.x + x * caja.escala, y: caja.y + y * caja.escala });
  for (const trazo of trazos) {
    const puntos = [];
    for (let i = 0; i < trazo.length - 1; i += 1) {
      for (let t = 0; t < 1; t += 0.12) {
        puntos.push([trazo[i][0] + (trazo[i + 1][0] - trazo[i][0]) * t, trazo[i][1] + (trazo[i + 1][1] - trazo[i][1]) * t]);
      }
    }
    puntos.push(trazo.at(-1));
    await cdp("Input.dispatchMouseEvent", { type: "mousePressed", ...punto(puntos[0]), button: "left", buttons: 1, clickCount: 1 });
    for (const p of puntos.slice(1)) {
      await cdp("Input.dispatchMouseEvent", { type: "mouseMoved", ...punto(p), button: "left", buttons: 1 });
    }
    await cdp("Input.dispatchMouseEvent", { type: "mouseReleased", ...punto(puntos.at(-1)), button: "left", buttons: 0, clickCount: 1 });
  }
}
const elipse = (cx, cy, rx, ry) => Array.from({ length: 41 }, (_, i) => [cx + rx * Math.sin((i / 40) * 2 * Math.PI), cy - ry * Math.cos((i / 40) * 2 * Math.PI)]);
const DIGITOS = {
  0: [elipse(70, 70, 30, 46)],
  1: [[[54, 40], [72, 22], [72, 120]]],
  4: [[[52, 22], [32, 86], [108, 86]], [[86, 30], [86, 122]]],
};

// CAPTURAS=usuarios node docs/capturar_pantallas.mjs  -> solo las de ese grupo (paginas, usuarios)
const grupos = (process.env.CAPTURAS || "").split(",").map((g) => g.trim()).filter(Boolean);
const toca = (grupo) => grupos.length === 0 || grupos.includes(grupo);

try {
  await mkdir(salida, { recursive: true });
  await cdp("Page.enable");
  await cdp("Runtime.enable");

  if (toca("paginas")) {
  await ir("/");
  await capturar("01_panel", superior);
  await capturar("02_panel_flujo", await rectangulo(".kpis", ".flujo"));

  await ir("/datos");
  await capturar("03_datos", superior);
  await capturar("04_datos_estadisticas", await rectangulo(".kpis", ".alerta.azul"));

  await ir("/random-forest");
  await clicEjemplo("Foráneo");
  await esperarA(`!document.getElementById("resultado-lleno").hidden && document.getElementById("veredicto-texto").textContent !== "—"`);
  await esperar(900);
  await capturar("05_prediccion_retraso", await rectangulo("#predictor"));
  await clicEjemplo("Entrega local");
  await esperarA(`document.getElementById("veredicto-texto").textContent.includes("tiempo")`);
  await esperar(900);
  await capturar("06_prediccion_a_tiempo", await rectangulo(".resultado-prediccion"));
  await capturar("07_rf_metricas", await rectangulo(".kpis", ".graficas.tres"));

  await ir("/kmeans");
  await capturar("08_kmeans", await rectangulo(".kpis", ".clusters"));

  await ir("/cnn");
  const codigo = "44100";
  for (const [i, digito] of [...codigo].entries()) await dibujar(i, DIGITOS[digito]);
  await clic("#leer-codigo");
  await esperarA(`!document.getElementById("codigo-leido").hidden`);
  await esperar(400);
  console.log("Código leído:", await evaluar(`document.getElementById("codigo-texto").textContent`));
  await capturar("09_cnn_lector", await rectangulo("#lector"));
  await clic("#muestras-mnist");
  await esperarA(`document.getElementById("codigo-detalle").textContent.includes("Real")`);
  await esperar(400);
  await capturar("10_cnn_mnist", await rectangulo("#lector"));
  await capturar("11_cnn_metricas", await rectangulo(".kpis"));

  await ir("/verificacion");
  await capturar("12_verificacion", superior);

  await ir("/documentacion");
  await capturar("13_documentacion", superior);
  }

  // Usuarios en MongoDB Atlas (requiere el .env con la conexión y la carga hecha)
  if (toca("usuarios")) {
    await ir("/usuarios");
    await capturar("16_usuarios", await rectangulo(".intro-actividad", ".dos-columnas"));
    await ir("/usuarios?q=M%C3%A9rida&tipo=PyME");
    await capturar("17_usuarios_consulta", await rectangulo("#consulta .bloque-titulo", "#consulta tbody tr:nth-child(6)"));
    await capturar("18_usuarios_paginacion", await rectangulo("#consulta tbody tr:nth-child(24)", ".paginacion"));
  }

  if (toca("paginas")) {
  // Bitácora flotante durante una tarea (ventana normal de 1440 × 900)
  await ir("/verificacion", false);
  await clic('.cabecera [data-tarea="verificacion"]');
  await esperarA(`document.getElementById("consola-estado").textContent === "Completada"`, 120000);
  await capturar("14_bitacora", superior);   // antes de que la página se recargue sola

  await vista(390, 844, true, 2);
  await cdp("Page.navigate", { url: base + "/" });
  await esperarA(`document.readyState === "complete"`);
  await esperar(600);
  await capturar("15_movil", { x: 0, y: 0, width: 390, height: 844 });   // una pantalla de celular
  }
} finally {
  socket.close();
  proceso.kill();
  await esperar(500);
  await rm(perfil, { recursive: true, force: true }).catch(() => {});
}
