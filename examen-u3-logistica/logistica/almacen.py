"""Persistencia de resultados: métricas en JSON y lectura de los CSV con caché.

Cada actividad guarda su sección en resultados/metricas.json; así la interfaz
web muestra los resultados sin volver a entrenar y los manuales los citan.
"""
from __future__ import annotations

import json
import threading
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .configuracion import RUTAS, Rutas

_CANDADO = threading.RLock()
_CACHE: dict[tuple[str, float], pd.DataFrame] = {}


def _convertir(valor):
    """Vuelve serializables los tipos de NumPy y pandas."""
    if isinstance(valor, dict):
        return {str(k): _convertir(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_convertir(v) for v in valor]
    if isinstance(valor, np.ndarray):
        return _convertir(valor.tolist())
    if isinstance(valor, np.generic):
        return valor.item()
    if isinstance(valor, float) and not np.isfinite(valor):
        return None
    if isinstance(valor, (Path, datetime)):
        return str(valor)
    return valor


def leer_metricas(rutas: Rutas = RUTAS) -> dict:
    with _CANDADO:
        if not rutas.metricas.exists():
            return {}
        try:
            return json.loads(rutas.metricas.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return {}


def guardar_seccion(nombre: str, contenido: dict, rutas: Rutas = RUTAS) -> dict:
    """Escribe una sección de metricas.json de forma atómica."""
    with _CANDADO:
        rutas.crear_carpetas()
        metricas = leer_metricas(rutas)
        contenido = dict(contenido)
        contenido["actualizado"] = datetime.now().isoformat(timespec="seconds")
        metricas[nombre] = _convertir(contenido)
        temporal = rutas.metricas.with_suffix(".tmp")
        temporal.write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")
        temporal.replace(rutas.metricas)
        return metricas[nombre]


def borrar_seccion(nombre: str, rutas: Rutas = RUTAS):
    with _CANDADO:
        metricas = leer_metricas(rutas)
        if metricas.pop(nombre, None) is not None:
            rutas.metricas.write_text(json.dumps(metricas, indent=2, ensure_ascii=False), encoding="utf-8")


def leer_csv(ruta: Path) -> pd.DataFrame:
    """Lee un CSV grande una sola vez mientras no cambie en disco."""
    ruta = Path(ruta)
    with _CANDADO:
        clave = (str(ruta), ruta.stat().st_mtime)
        if clave not in _CACHE:
            for anterior in [k for k in _CACHE if k[0] == str(ruta)]:
                del _CACHE[anterior]
            _CACHE[clave] = pd.read_csv(ruta)
        return _CACHE[clave]


def cargar_envios(rutas: Rutas = RUTAS) -> pd.DataFrame:
    if not rutas.csv_envios.exists():
        raise FileNotFoundError("Primero ejecuta la Actividad 1: generación de datos.")
    return leer_csv(rutas.csv_envios)


def olvidar_cache():
    with _CANDADO:
        _CACHE.clear()
