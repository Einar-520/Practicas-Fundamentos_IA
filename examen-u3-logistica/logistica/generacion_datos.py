"""Actividad 1: generación de datos de envíos (Bloque 2 del programa original).

Conserva la regla del profesor: cinco variables aleatorias se combinan en una
puntuación lineal; la función sigmoide la convierte en probabilidad y un sorteo
decide si el envío se retrasa. Con la semilla 42 se obtiene exactamente el mismo
conjunto que con p28examenunidad3.py.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import almacen, graficas
from .configuracion import (COEFICIENTES, DESCRIPCION_VARIABLES, INTERCEPTO, MAXIMO_ENVIOS,
                            MINIMO_ENVIOS, OBJETIVO, RUTAS, SEMILLA, TOTAL_ENVIOS, VARIABLES,
                            Rutas, avisar_consola)


def puntuacion_riesgo(datos) -> np.ndarray:
    """Puntuación lineal del programa original (acepta DataFrame o diccionario)."""
    total = np.full(np.shape(np.asarray(datos["distancia_km"], dtype=float)), INTERCEPTO)
    for variable, (coeficiente, centro, escala) in COEFICIENTES.items():
        total = total + coeficiente * ((np.asarray(datos[variable], dtype=float) - centro) / escala)
    return total


def sigmoide(valores):
    return 1.0 / (1.0 + np.exp(-np.asarray(valores, dtype=float)))


def probabilidad_teorica(datos) -> np.ndarray:
    return sigmoide(puntuacion_riesgo(datos))


def generar(total: int = TOTAL_ENVIOS, semilla: int = SEMILLA) -> pd.DataFrame:
    """Mismo orden de sorteos que el original para reproducir sus datos."""
    if not MINIMO_ENVIOS <= total <= MAXIMO_ENVIOS:
        raise ValueError(f"El total de envíos debe estar entre {MINIMO_ENVIOS:,} y {MAXIMO_ENVIOS:,}.")
    rng = np.random.RandomState(semilla)     # equivalente a np.random.seed(42)
    distancia_km = rng.uniform(1, 1500, total)
    peso_kg = rng.uniform(0.1, 40, total)
    trafico = rng.randint(1, 11, total)
    preparacion_horas = rng.uniform(0.1, 12, total)
    paquetes = rng.randint(1, 21, total)
    datos = pd.DataFrame({
        "distancia_km": distancia_km,
        "peso_kg": peso_kg,
        "trafico": trafico,
        "preparacion_horas": preparacion_horas,
        "paquetes": paquetes,
    })
    probabilidad = probabilidad_teorica(datos)
    datos[OBJETIVO] = (rng.random_sample(total) < probabilidad).astype(int)
    return datos


def resumen(datos: pd.DataFrame) -> dict:
    conteo = datos[OBJETIVO].value_counts().sort_index()
    describe = datos.describe().T
    return {
        "total": int(len(datos)),
        "columnas": list(datos.columns),
        "tipos": {c: str(t) for c, t in datos.dtypes.items()},
        "nulos": int(datos.isnull().sum().sum()),
        "memoria_mb": float(datos.memory_usage(deep=True).sum() / 1024 ** 2),
        "primeros": datos.head(10).round(4).to_dict(orient="records"),
        "describe": {c: {k: float(v) for k, v in fila.items()} for c, fila in describe.iterrows()},
        "distribucion": {int(k): int(v) for k, v in conteo.items()},
        "porcentaje_retrasos": float(datos[OBJETIVO].mean() * 100),
        "probabilidad_media": float(probabilidad_teorica(datos).mean()),
    }


def ejecutar(total: int = TOTAL_ENVIOS, rutas: Rutas = RUTAS, avisar=avisar_consola,
             semilla: int = SEMILLA) -> pd.DataFrame:
    avisar("ACTIVIDAD 1: GENERACIÓN DE DATOS")
    avisar(f"Generando {total:,} envíos con semilla {semilla}…")
    inicio = time.perf_counter()
    rutas.crear_carpetas()
    datos = generar(total, semilla)
    generacion = time.perf_counter() - inicio

    datos.to_csv(rutas.csv_envios, index=False)
    almacen.olvidar_cache()
    info = resumen(datos)
    avisar(f"Retrasados: {info['distribucion'].get(1, 0):,} ({info['porcentaje_retrasos']:.2f} %) · "
           f"a tiempo: {info['distribucion'].get(0, 0):,}")

    muestra = datos.sample(min(len(datos), 100_000), random_state=semilla)
    graficas.distribucion_retrasos(info["distribucion"], rutas.resultados / "distribucion_retrasos.png")
    graficas.histogramas(muestra, VARIABLES, DESCRIPCION_VARIABLES, rutas.resultados / "distribuciones_variables.png")

    info.update({"semilla": semilla, "archivo": rutas.csv_envios.name,
                 "tamano_csv_mb": rutas.csv_envios.stat().st_size / 1024 ** 2,
                 "segundos_generacion": generacion,
                 "segundos_total": time.perf_counter() - inicio})
    almacen.guardar_seccion("datos", info, rutas)
    avisar(f"Datos guardados en {rutas.csv_envios.name} ({info['tamano_csv_mb']:.1f} MB) "
           f"en {info['segundos_total']:.1f} s.")
    return datos
