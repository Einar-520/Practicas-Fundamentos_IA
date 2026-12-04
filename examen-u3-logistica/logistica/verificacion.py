"""Actividad 5: verificación general (Bloque 6 del original, ampliado).

Conserva los cuatro assert del profesor (registros, nulos, 3 clusters y
retraso binario) y agrega comprobaciones de rangos, reproducibilidad, modelos
guardados y métricas mínimas. Cada comprobación se reporta por separado para
mostrarla en la interfaz; en consola se comporta como el original y lanza
AssertionError si alguna falla.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import almacen, bosque_aleatorio, agrupamiento, red_convolucional
from .configuracion import N_CLUSTERS, OBJETIVO, RANGOS, RUTAS, SEMILLA, VARIABLES, Rutas, avisar_consola
from .generacion_datos import generar

UMBRALES = {"auc_rf": 0.85, "f1_rf": 0.55, "silueta": 0.10, "exactitud_cnn": 0.97}


def _comprobar(lista, clave, descripcion, condicion, detalle="", original=False):
    try:
        ok = bool(condicion() if callable(condicion) else condicion)
        error = ""
    except Exception as exc:  # una comprobación nunca detiene a las demás
        ok, error = False, f"{type(exc).__name__}: {exc}"
    lista.append({"clave": clave, "descripcion": descripcion, "ok": ok,
                  "detalle": error or detalle, "original": original})
    return ok


def verificar(datos: pd.DataFrame | None = None, rutas: Rutas = RUTAS, avisar=avisar_consola,
              total_esperado: int | None = None, incluir_cnn: bool = True) -> dict:
    avisar("ACTIVIDAD 5: VERIFICACIÓN GENERAL")
    inicio = time.perf_counter()
    metricas = almacen.leer_metricas(rutas)
    if datos is None:
        origen = rutas.csv_segmentados if rutas.csv_segmentados.exists() else rutas.csv_envios
        datos = almacen.leer_csv(origen)
    total_esperado = total_esperado or metricas.get("datos", {}).get("total", len(datos))
    checks: list[dict] = []

    # --- Las cuatro validaciones del programa original ---
    _comprobar(checks, "total", f"Total de registros = {total_esperado:,}",
               len(datos) == total_esperado, f"{len(datos):,} registros", original=True)
    nulos = int(datos.isnull().sum().sum())
    _comprobar(checks, "nulos", "Sin valores nulos", nulos == 0, f"{nulos} nulos", original=True)
    clusters = int(datos["cluster"].nunique()) if "cluster" in datos else 0
    _comprobar(checks, "clusters", f"Cantidad de clusters = {N_CLUSTERS}", clusters == N_CLUSTERS,
               f"{clusters} clusters", original=True)
    _comprobar(checks, "binaria", "«retraso» solo contiene 0 y 1", datos[OBJETIVO].isin([0, 1]).all(),
               f"valores: {sorted(datos[OBJETIVO].unique().tolist())}", original=True)

    # --- Comprobaciones agregadas ---
    fuera = {v: int(((datos[v] < RANGOS[v][0]) | (datos[v] > RANGOS[v][1])).sum()) for v in VARIABLES}
    _comprobar(checks, "rangos", "Variables dentro de los rangos de generación", sum(fuera.values()) == 0,
               ", ".join(f"{v}: {n}" for v, n in fuera.items() if n) or "todas dentro de rango")
    columnas = VARIABLES + [OBJETIVO]
    _comprobar(checks, "reproducible", "Misma semilla ⇒ mismos datos (primeros 1,000)",
               lambda: np.allclose(generar(len(datos), SEMILLA).head(1000)[columnas].to_numpy(),
                                   datos.head(1000)[columnas].to_numpy()),
               f"semilla {SEMILLA}")
    tasa = float(datos[OBJETIVO].mean())
    _comprobar(checks, "ambas_clases", "Hay envíos a tiempo y retrasados", 0 < tasa < 1, f"{tasa:.2%} retrasados")

    rf = metricas.get("random_forest", {})
    _comprobar(checks, "modelo_rf", "Modelo Random Forest guardado y funcional",
               lambda: len(bosque_aleatorio.predecir(datos.head(5), rutas)) == 5, rutas.modelo_rf.name)
    _comprobar(checks, "auc_rf", f"AUC del Random Forest ≥ {UMBRALES['auc_rf']}",
               rf.get("auc", 0) >= UMBRALES["auc_rf"], f"AUC = {rf.get('auc', 0):.4f}")
    _comprobar(checks, "f1_rf", f"F1 del Random Forest ≥ {UMBRALES['f1_rf']}",
               rf.get("f1", 0) >= UMBRALES["f1_rf"], f"F1 = {rf.get('f1', 0):.4f}")
    _comprobar(checks, "rf_vs_base", "Random Forest supera al azar (AUC > 0.5)",
               rf.get("auc", 0) > 0.5, f"línea base de exactitud {rf.get('linea_base', 0):.2%}")

    km = metricas.get("kmeans", {})
    _comprobar(checks, "modelo_kmeans", "K-Means y escalador guardados y funcionales",
               lambda: agrupamiento.asignar(datos.head(5), rutas)["cluster"].between(0, N_CLUSTERS - 1).all(),
               f"{rutas.modelo_kmeans.name}, {rutas.escalador.name}")
    _comprobar(checks, "suma_clusters", "La suma de envíos por cluster coincide con el total",
               sum(km.get("cantidad", {}).values()) == len(datos), f"{sum(km.get('cantidad', {}).values()):,}")
    _comprobar(checks, "silueta", f"Coeficiente de silueta ≥ {UMBRALES['silueta']}",
               km.get("silueta", -1) >= UMBRALES["silueta"], f"silueta = {km.get('silueta', 0):.3f}")

    if incluir_cnn:
        cnn = metricas.get("cnn", {})
        disponible = red_convolucional.torch_disponible()
        _comprobar(checks, "modelo_cnn", "Pesos de la CNN guardados y cargables",
                   lambda: disponible and red_convolucional.cargar_red(rutas) is not None,
                   rutas.modelo_cnn.name if disponible else "PyTorch no está instalado")
        _comprobar(checks, "exactitud_cnn", f"Exactitud de la CNN ≥ {UMBRALES['exactitud_cnn']:.0%}",
                   cnn.get("exactitud", 0) >= UMBRALES["exactitud_cnn"], f"{cnn.get('exactitud', 0):.2%}")

    correctas = sum(c["ok"] for c in checks)
    resultado = {"comprobaciones": checks, "correctas": correctas, "total": len(checks),
                 "todas_correctas": correctas == len(checks), "registros": int(len(datos)),
                 "columnas": list(datos.columns), "segundos": time.perf_counter() - inicio}
    for c in checks:
        avisar(f"  [{'OK' if c['ok'] else 'X '}] {c['descripcion']} · {c['detalle']}")
    almacen.guardar_seccion("verificacion", resultado, rutas)
    avisar("TODAS LAS VALIDACIONES FUERON CORRECTAS." if resultado["todas_correctas"]
           else f"{len(checks) - correctas} validación(es) fallaron.")
    return resultado


def afirmar(resultado: dict):
    """Comportamiento del original: detener el programa si algo falla."""
    for c in resultado["comprobaciones"]:
        assert c["ok"], f"Falló: {c['descripcion']} ({c['detalle']})"
