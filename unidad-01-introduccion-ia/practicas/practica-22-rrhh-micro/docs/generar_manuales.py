"""Genera docs/Manual_Tecnico.pdf y docs/Manual_Usuario.pdf.

    bash ejecutar.sh manuales            los dos manuales
    bash ejecutar.sh manuales tecnico    solo uno (tecnico | usuario)

Las rutas, los índices, la tabla de vacaciones y las pruebas se leen del código, así el manual no se
desactualiza. Los conteos de Atlas se consultan en vivo; con RRHH_SIN_ATLAS=1 (o sin conexión) el
manual técnico se genera igual y lo indica.
"""
from __future__ import annotations

import os
import platform
import sys
import unittest
from collections import defaultdict
from importlib import metadata
from pathlib import Path

DOCS = Path(__file__).resolve().parent
RAIZ = DOCS.parent
sys.path[:0] = [str(RAIZ), str(DOCS)]

from manual import estilo, tecnico, usuario      # noqa: E402
from rrhh import config as cfg, crear_app, indices  # noqa: E402
from rrhh.servicios.empleados import dias_por_ley  # noqa: E402
from rrhh.utilidades import hoy                     # noqa: E402

MANUALES = {"tecnico": tecnico, "usuario": usuario}
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
TRAMOS_LEY = [("1", 1), ("2", 2), ("3", 3), ("4", 4), ("5", 5), ("6–10", 6), ("11–15", 11), ("16–20", 16),
              ("21–25", 21), ("26–30", 26), ("31–35", 31)]


def rutas() -> list[tuple[list[str], str, str]]:
    app = crear_app(configuracion={"TESTING": True})
    filas = [(sorted(r.methods - {"HEAD", "OPTIONS"}), r.rule, r.endpoint)
             for r in app.url_map.iter_rules() if r.endpoint != "static"]
    return sorted(filas, key=lambda f: (f[1], f[0]))


def pruebas() -> dict[str, list[str]]:
    grupos: dict[str, list[str]] = defaultdict(list)

    def recorrer(suite):
        for elemento in suite:
            if isinstance(elemento, unittest.TestSuite):
                recorrer(elemento)
            else:
                grupos[type(elemento).__name__].append(elemento._testMethodName)

    recorrer(unittest.defaultTestLoader.discover(str(RAIZ / "tests"), top_level_dir=str(RAIZ)))
    return dict(grupos)


def estado_atlas():
    if os.getenv("RRHH_SIN_ATLAS"):
        return None
    try:
        from rrhh.db import get_db
        from rrhh.servicios import sistema
        return sistema.estado(get_db())
    except Exception as error:              # sin .env, sin internet o IP no autorizada
        print(f"  Aviso: no se consultó Atlas ({type(error).__name__}); el manual lo indicará.")
        return None


def versiones() -> dict[str, str]:
    salida = {"python": platform.python_version()}
    for paquete in ("flask", "jinja2", "pymongo", "python-dotenv", "mongomock", "reportlab"):
        try:
            salida[paquete] = metadata.version(paquete)
        except metadata.PackageNotFoundError:
            pass
    return salida


def contexto() -> dict:
    fecha = hoy()
    atlas = estado_atlas()
    lista_pruebas = pruebas()
    empleados = atlas["colecciones"]["empleados"] if atlas else 100_000
    return {
        "cfg": cfg,
        "rutas": rutas(),
        "indices": indices.descripcion(),
        "ley": [(texto, dias_por_ley(anios)) for texto, anios in TRAMOS_LEY],
        "pruebas": lista_pruebas,
        "total_pruebas": sum(len(p) for p in lista_pruebas.values()),
        "atlas": atlas,
        "versiones": versiones(),
        "version_mongo": (atlas or {}).get("version") or "8.0",
        "empleados_texto": f"{empleados:,}",
        "fecha": f"{MESES[fecha.month - 1]} de {fecha.year}",
        "fecha_generacion": f"{fecha.day} de {MESES[fecha.month - 1]} de {fecha.year}",
    }


def main(argumentos: list[str]) -> int:
    elegidos = argumentos or list(MANUALES)
    desconocidos = [a for a in elegidos if a not in MANUALES]
    if desconocidos:
        print(f"Manual desconocido: {', '.join(desconocidos)}. Opciones: {', '.join(MANUALES)}.")
        return 2
    print(f"Fuentes: {', '.join(f'{k} → {v}' for k, v in estilo.FUENTES.items())}")
    ctx = contexto()
    for nombre in elegidos:
        modulo = MANUALES[nombre]
        destino = DOCS / modulo.ARCHIVO
        paginas = estilo.generar(destino, modulo.construir, ctx, modulo.portada(ctx), DOCS / "capturas")
        print(f"  {destino.relative_to(RAIZ)}: {paginas} páginas")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
