/**
 * Capturas de pantalla del manual de usuario (docs/capturas/*.jpg).
 *
 * Abre Chrome o Edge sin ventana y lo controla con el protocolo DevTools (sin npm).
 * Requiere el servidor activo (bash ejecutar.sh web) y, para que las tablas tengan datos,
 * la carga masiva y los datos de ejemplo (bash ejecutar.sh demo).
 *
 *   node docs/capturar_pantallas.mjs                 todas las capturas del manual
 *   CAPTURAS=completas node docs/capturar_pantallas.mjs   páginas completas (para revisar el diseño)
 *   RRHH_URL=http://127.0.0.1:5000 CHROME="ruta/a/chrome" node docs/capturar_pantallas.mjs
 */
import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { mkdir, writeFile } from "node:fs/promises";
import { tmpdir } from "node:os";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const salida = process.env.RRHH_SALIDA || resolve(dirname(fileURLToPath(import.meta.url)), "capturas");
const base = process.env.RRHH_URL || "http://127.0.0.1:5000";
const grupos = (process.env.CAPTURAS || "manual").split(",");
const navegador = [
  process.env.CHROME,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
].filter(Boolean).find(existsSync);
if (!navegador) throw new Error("No se encontró Chrome ni Edge; define la variable CHROME.");

const ANCHO = 1360;
const ESCALA = 1.5;
const puerto = 9341;
const esperar = (ms) => new Promise((listo) => setTimeout(listo, ms));

const proceso = spawn(navegador, [
  `--remote-debugging-port=${puerto}`, `--user-data-dir=${join(tmpdir(), "rrhh-micro-capturas")}`, "--headless=new",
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

async function vista(ancho, alto, movil = false) {
  await cdp("Emulation.setDeviceMetricsOverride", { width: ancho, height: alto, deviceScaleFactor: ESCALA, mobile: movil });
}

/** Ajusta la ventana a la altura del contenido: así todo queda dentro de la captura. */
async function ajustar(ancho = ANCHO, movil = false) {
  await esperarA(`document.readyState === "complete"`);
  await evaluar("document.fonts.ready.then(() => true)");
  const alto = await evaluar("document.documentElement.scrollHeight");
  await vista(ancho, alto, movil);
  await esperar(300);
}

async function ir(ruta, ancho = ANCHO, movil = false) {
  await vista(ancho, 900, movil);
  await cdp("Page.navigate", { url: base + ruta });
  await esperar(400);
  await ajustar(ancho, movil);
}

async function rectangulo(selectorInicio, selectorFin = selectorInicio, margen = 14) {
  return evaluar(`(() => {
    const a = document.querySelector(${JSON.stringify(selectorInicio)}).getBoundingClientRect();
    const b = document.querySelector(${JSON.stringify(selectorFin)}).getBoundingClientRect();
    const izquierda = Math.min(a.left, b.left) - ${margen}, arriba = Math.min(a.top, b.top) - ${margen};
    return { x: Math.max(0, izquierda), y: Math.max(0, arriba + scrollY),
             width: Math.max(a.right, b.right) - Math.max(0, izquierda) + ${margen},
             height: Math.max(a.bottom, b.bottom) - arriba + ${margen} };
  })()`);
}

async function capturar(nombre, recorte) {
  const parametros = { format: "jpeg", quality: 90, captureBeyondViewport: true };
  if (recorte) parametros.clip = { ...recorte, scale: 1 };
  const { data } = await cdp("Page.captureScreenshot", parametros);
  await writeFile(join(salida, `${nombre}.jpg`), Buffer.from(data, "base64"));
  console.log("Captura:", nombre);
}

/** Enlace de la ficha del primer empleado de una lista. */
const primeraFicha = () => evaluar(`document.querySelector(".tabla tbody a.persona-nombre").getAttribute("href")`);

async function enviarFormulario(selectorFormulario, valores) {
  await evaluar(`(() => {
    const f = document.querySelector(${JSON.stringify(selectorFormulario)});
    for (const [nombre, valor] of Object.entries(${JSON.stringify(valores)})) f.elements[nombre].value = valor;
    f.requestSubmit();
  })()`);
  await esperar(600);
  await esperarA(`document.readyState === "complete"`);
}

try {
  await mkdir(salida, { recursive: true });
  await cdp("Page.enable");
  await cdp("Runtime.enable");
  // Las confirmaciones (¿Dar de baja…?) se aceptan solas en caso de aparecer
  socket.addEventListener("message", ({ data }) => {
    if (JSON.parse(data).method === "Page.javascriptDialogOpening") cdp("Page.handleJavaScriptDialog", { accept: true });
  });

  if (grupos.includes("completas")) {
    for (const [nombre, ruta] of [["panel", "/"], ["empleados", "/empleados/"], ["nuevo", "/empleados/nuevo"],
      ["asistencia", "/asistencia/"], ["permisos", "/permisos/"], ["reporte", "/reportes/"],
      ["nomina", "/reportes/nomina"], ["atlas", "/reportes/atlas"]]) {
      await ir(ruta);
      await capturar(`completa_${nombre}`);
    }
    await ir("/permisos/?estado=Aprobado&q=Viaje");
    await ir(await primeraFicha());
    await capturar("completa_ficha");
    await ir("/", 390, true);
    await capturar("completa_movil");
  }

  if (grupos.includes("manual")) {
    // Panel general
    await ir("/");
    await capturar("01_panel", await rectangulo(".barra", ".rejilla.dos-uno", 0));
    await capturar("02_panel_graficas", await rectangulo(".rejilla.dos"));

    // Empleados: lista con filtros, paginación, ficha y formulario con errores
    await ir("/empleados/?departamento=Ventas&estado=activos");
    await capturar("03_empleados", await rectangulo(".encabezado", ".tabla tbody tr:nth-child(7)"));
    await capturar("04_empleados_paginacion", await rectangulo(".tabla tbody tr:nth-child(23)", ".paginacion"));

    await ir("/permisos/?estado=Aprobado&q=Viaje");
    const ficha = await primeraFicha();
    await ir(ficha);
    await capturar("05_ficha", await rectangulo(".perfil", ".rejilla.tres"));
    await capturar("06_ficha_historial", await rectangulo(".rejilla.dos", ".zona-peligro"));

    await ir("/empleados/nuevo");
    await enviarFormulario("form.formulario", {
      nombre: "Lucía Herrera Campos", correo: "lucia.herrera@", telefono: "55 1234", rfc: "HECL920714",
      nss: "", puesto: "Auxiliar contable", departamento: "Administración", turno: "Matutino", salario: "",
      fecha_ingreso: "2025-01-15",
    });
    await ajustar();
    await capturar("07_formulario_errores", await rectangulo(".encabezado", ".barra-acciones"));

    // Asistencia del día
    await ir("/asistencia/");
    await capturar("08_asistencia", await rectangulo(".encabezado", ".tabla tbody tr:nth-child(8)"));

    // Permisos: formulario con el saldo de vacaciones y lista de solicitudes
    await ir("/permisos/?estado=Pendiente");
    const solicitante = await evaluar(`new URL(document.querySelector(".tabla tbody a.persona-nombre").href).pathname.split("/")[2]`);
    await ir(`/permisos/?estado=Pendiente&empleado=${solicitante}`);
    await capturar("09_permisos", await rectangulo(".encabezado", ".rejilla.uno-dos"));

    // Reportes
    await ir("/reportes/");
    await capturar("10_reporte_asistencia", await rectangulo(".encabezado", ".rejilla.dos-uno"));
    await ir("/reportes/nomina");
    await capturar("11_reporte_nomina", await rectangulo(".encabezado", "section.tarjeta"));
    await ir("/reportes/atlas");
    await capturar("12_reporte_atlas", await rectangulo(".pestanas.grandes", ".rejilla.dos"));

    // Celular
    await ir("/asistencia/", 390, true);
    await capturar("13_movil", { x: 0, y: 0, width: 390, height: 900 });
  }
} finally {
  socket.close();
  proceso.kill();
}
