"""Genera los manuales en PDF con las métricas y capturas actuales.

    python docs/generar_manuales.py              ambos manuales
    python docs/generar_manuales.py tecnico      solo docs/Manual_Tecnico.pdf
    python docs/generar_manuales.py usuario      solo docs/Manual_Usuario.pdf

Requiere reportlab y haber ejecutado las actividades (resultados/metricas.json).
Para actualizar las capturas: node docs/capturar_pantallas.mjs con la web activa.
"""
from __future__ import annotations

import json
import re
import sys
import time
import unittest
from collections import Counter
from datetime import date
from importlib import metadata
from pathlib import Path

DOCS = Path(__file__).resolve().parent
RAIZ = DOCS.parent
sys.path[:0] = [str(RAIZ), str(DOCS)]

from logistica import configuracion as cfg  # noqa: E402
from logistica.pipeline import versiones as versiones_actuales  # noqa: E402

import contenido_tecnico  # noqa: E402
import contenido_usuario  # noqa: E402
from plantilla_pdf import Contador, Manual  # noqa: E402

VERSION = "1.0"
ALUMNO = "Einar Ivan Lazcano Luna"
MATERIA = "Fundamentos de Inteligencia Artificial"
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
SECCIONES = ["datos", "random_forest", "kmeans", "verificacion"]
ARCHIVOS = ["datos/envios_logistica.csv", "modelos/random_forest.joblib", "modelos/kmeans.joblib",
            "modelos/escalador.joblib", "modelos/cnn_logistica.pth", "resultados/envios_segmentados.csv",
            "resultados/metricas.json"]


def leer_metricas() -> dict:
    ruta = RAIZ / "resultados" / "metricas.json"
    metricas = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    faltan = [s for s in SECCIONES if s not in metricas]
    if faltan:
        sys.exit(f"Faltan resultados de: {', '.join(faltan)}. Ejecuta primero las actividades "
                 "(bash ejecutar.sh consola) y vuelve a generar los manuales.")
    return metricas


def versiones(metricas: dict) -> dict:
    """Versiones del intérprete que ejecutó las actividades (metricas.json) y, si faltan, las de este."""
    registradas = metricas.get("entorno", {}).get("versiones", {})
    actuales = versiones_actuales()
    v = {k: registradas.get(k) or actuales.get(k) or "—" for k in actuales}
    v["torch"] = f"{v['torch']} / {v['torchvision']}"
    v["matplotlib"] = f"{v['matplotlib']} / {v['seaborn']}"
    v["pymongo"] = f"{v['pymongo']} / {v['python-dotenv']}"
    v["reportlab"] = metadata.version("reportlab")
    return v


def medicion(metricas: dict) -> dict:
    entorno = metricas.get("entorno", {})
    segundos, memoria = entorno.get("segundos_total"), entorno.get("memoria_max_gb")
    total = f"{segundos:.1f} s ({int(segundos // 60)} min {round(segundos % 60):02d} s)" if segundos else "—"
    return {"total": total, "memoria": f"{memoria:.1f} GB" if memoria else "sin medir"}


def tamano(ruta: Path) -> str:
    b = ruta.stat().st_size
    return f"{b / 1024 ** 2:,.1f} MB" if b >= 1024 ** 2 else f"{b / 1024:,.1f} KB"


def contar_pruebas() -> Counter:
    """Pruebas por archivo, descubiertas igual que con «python -m unittest»."""
    pendientes, conteo = [unittest.defaultTestLoader.discover(str(RAIZ / "tests"), top_level_dir=str(RAIZ))], Counter()
    while pendientes:
        elemento = pendientes.pop()
        if isinstance(elemento, unittest.TestSuite):
            pendientes.extend(elemento)
        else:
            conteo[elemento.id().split(".")[1]] += 1
    return Counter(dict(sorted(conteo.items())))


def portada(titulo: str, descripcion: str, hoy: date) -> dict:
    return {"titulo": titulo, "sistema": cfg.SISTEMA, "marca": cfg.MARCA, "empresa": cfg.EMPRESA,
            "antetitulo": f"Examen de la Unidad 3 · {MATERIA}", "descripcion": descripcion, "autor": ALUMNO,
            "ficha": [("Empresa", "Logística Mexicana\nS.A. de C.V."), ("Materia", "Fundamentos de\nInteligencia Artificial"),
                      ("Alumno", "Einar Ivan\nLazcano Luna"), ("Versión", f"{VERSION}\n{MESES[hoy.month - 1].capitalize()} de {hoy.year}")]}


def paginas(ruta: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", ruta.read_bytes()))


def generar(cual: str, metricas: dict, hoy: date) -> Path:
    inicio = time.perf_counter()
    Contador.reiniciar()
    capturas, resultados = DOCS / "capturas", RAIZ / "resultados"
    if cual == "usuario":
        ruta = DOCS / "Manual_Usuario.pdf"
        datos = portada("Manual de Usuario", "Guía paso a paso para usar la interfaz web: generar los datos, predecir "
                        "retrasos, segmentar envíos, leer códigos postales escritos a mano y verificar los resultados.", hoy)
        historia = contenido_usuario.contenido(metricas, cfg, capturas, resultados)
    else:
        ruta = DOCS / "Manual_Tecnico.pdf"
        datos = portada("Manual Técnico", "Arquitectura, módulos, modelos de aprendizaje automático, API web, "
                        "seguridad, instalación, pruebas y resultados medidos con "
                        f"{metricas['datos']['total']:,} envíos.", hoy)
        conteo = contar_pruebas()
        contexto = {"resultados": resultados, "versiones": versiones(metricas), "medicion": medicion(metricas),
                    "archivos": [(a, tamano(RAIZ / a)) for a in ARCHIVOS if (RAIZ / a).exists()],
                    "pruebas": conteo, "pruebas_total": sum(conteo.values())}
        historia = contenido_tecnico.contenido(metricas, cfg, contexto)
    Manual(ruta, datos).construir(historia)
    print(f"{ruta.relative_to(RAIZ)}: {paginas(ruta)} páginas, {tamano(ruta)}, {time.perf_counter() - inicio:.1f} s")
    return ruta


def main(argumentos: list[str]) -> None:
    cuales = argumentos or ["tecnico", "usuario"]
    desconocidos = set(cuales) - {"tecnico", "usuario"}
    if desconocidos:
        sys.exit(f"Manual desconocido: {', '.join(sorted(desconocidos))}. Usa «tecnico» o «usuario».")
    metricas, hoy = leer_metricas(), date.today()
    for cual in cuales:
        generar(cual, metricas, hoy)


if __name__ == "__main__":
    main(sys.argv[1:])
