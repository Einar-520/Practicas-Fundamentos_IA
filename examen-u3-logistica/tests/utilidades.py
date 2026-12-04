"""Proyecto de prueba compartido: 5,000 envíos en una carpeta temporal.

Se entrena una sola vez por ejecución de las pruebas para que sean rápidas y
no toquen los datos ni los modelos reales del proyecto.
"""
from __future__ import annotations

import atexit
import shutil
import tempfile
from pathlib import Path

from logistica import pipeline
from logistica.configuracion import Rutas

ENVIOS_PRUEBA = 5_000
_PROYECTO: dict = {}


def silencio(_mensaje: str):
    """Sustituye a print() en las actividades durante las pruebas."""


def proyecto_entrenado() -> tuple[Rutas, dict]:
    """Rutas temporales con las actividades 1, 2, 3 y 5 ya ejecutadas."""
    if not _PROYECTO:
        carpeta = Path(tempfile.mkdtemp(prefix="logistica_pruebas_"))
        atexit.register(shutil.rmtree, carpeta, ignore_errors=True)
        rutas = Rutas(carpeta)
        resultado = pipeline.ejecutar_todo(rutas, silencio, envios=ENVIOS_PRUEBA, cnn=False)
        _PROYECTO.update(rutas=rutas, verificacion=resultado)
    return _PROYECTO["rutas"], _PROYECTO["verificacion"]
