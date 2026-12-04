"""Actividad 2: aprendizaje supervisado con Random Forest (Bloque 3 del original).

Predice si un envío llegará con retraso. Se conservan la partición 80/20
estratificada, la semilla y los hiperparámetros del profesor; se agregan el
AUC, la curva ROC, el reporte por clase en JSON y la predicción individual.
"""
from __future__ import annotations

import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix, f1_score,
                             precision_score, recall_score, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split

from . import almacen, graficas
from .configuracion import (DESCRIPCION_VARIABLES, ETIQUETAS_CLASE, OBJETIVO, PARAMETROS_RF,
                            PROPORCION_PRUEBA, RUTAS, SEMILLA, VARIABLES, Rutas, avisar_consola)

_MODELO = {"ruta": None, "mtime": None, "modelo": None}


def entrenar(datos: pd.DataFrame, rutas: Rutas = RUTAS, avisar=avisar_consola,
             parametros: dict | None = None) -> dict:
    avisar("ACTIVIDAD 2: RANDOM FOREST")
    parametros = {**PARAMETROS_RF, **(parametros or {})}
    X = datos[VARIABLES]
    y = datos[OBJETIVO]
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=PROPORCION_PRUEBA, random_state=SEMILLA, stratify=y)
    avisar(f"Entrenamiento: {len(X_train):,} · Prueba: {len(X_test):,}")

    modelo = RandomForestClassifier(**parametros)
    avisar(f"Entrenando {parametros['n_estimators']} árboles (profundidad máx. {parametros['max_depth']})…")
    inicio = time.perf_counter()
    modelo.fit(X_train, y_train)
    segundos_entrenamiento = time.perf_counter() - inicio

    predicciones = modelo.predict(X_test)
    probabilidades = modelo.predict_proba(X_test)[:, 1]
    matriz = confusion_matrix(y_test, predicciones, labels=[0, 1])
    fpr, tpr, _ = roc_curve(y_test, probabilidades)
    auc = roc_auc_score(y_test, probabilidades)
    metricas = {
        "accuracy": accuracy_score(y_test, predicciones),
        "precision": precision_score(y_test, predicciones, zero_division=0),
        "recall": recall_score(y_test, predicciones, zero_division=0),
        "f1": f1_score(y_test, predicciones, zero_division=0),
        "auc": auc,
    }
    for nombre, valor in metricas.items():
        avisar(f"  {nombre:<10} {valor:.4f}")
    reporte = classification_report(y_test, predicciones, zero_division=0, output_dict=True,
                                     target_names=ETIQUETAS_CLASE)
    importancias = (pd.DataFrame({"variable": VARIABLES, "importancia": modelo.feature_importances_})
                    .sort_values("importancia", ascending=False))
    importancias.to_csv(rutas.resultados / "importancia_variables.csv", index=False)

    graficas.matriz_confusion(matriz, ETIQUETAS_CLASE, "Matriz de confusión · Random Forest",
                              rutas.resultados / "matriz_confusion.png")
    graficas.importancia_variables([DESCRIPCION_VARIABLES[v][0] for v in importancias["variable"]],
                                   importancias["importancia"].to_numpy(),
                                   rutas.resultados / "importancia_variables.png")
    pasos = np.linspace(0, len(fpr) - 1, min(len(fpr), 400)).astype(int)
    graficas.curva_roc(fpr[pasos], tpr[pasos], auc, rutas.resultados / "curva_roc.png")

    avisar("Guardando el modelo (joblib comprimido)…")
    joblib.dump(modelo, rutas.modelo_rf, compress=3)
    nodos = int(sum(arbol.tree_.node_count for arbol in modelo.estimators_))
    resultado = {
        **metricas,
        "matriz_confusion": matriz,
        "reporte": reporte,
        "importancias": importancias.to_dict(orient="records"),
        "entrenamiento": int(len(X_train)), "prueba": int(len(X_test)),
        "parametros": {k: v for k, v in parametros.items()},
        "nodos_totales": nodos,
        "profundidad_media": float(np.mean([a.get_depth() for a in modelo.estimators_])),
        "segundos_entrenamiento": segundos_entrenamiento,
        "tamano_modelo_mb": rutas.modelo_rf.stat().st_size / 1024 ** 2,
        "linea_base": float(max(y_test.mean(), 1 - y_test.mean())),
    }
    almacen.guardar_seccion("random_forest", resultado, rutas)
    avisar(f"Random Forest listo en {segundos_entrenamiento:.1f} s · {nodos:,} nodos en total.")
    return resultado


def cargar_modelo(rutas: Rutas = RUTAS) -> RandomForestClassifier:
    """Carga el modelo una sola vez mientras el archivo no cambie."""
    if not rutas.modelo_rf.exists():
        raise FileNotFoundError("Primero entrena el Random Forest (Actividad 2).")
    mtime = rutas.modelo_rf.stat().st_mtime
    if _MODELO["ruta"] != rutas.modelo_rf or _MODELO["mtime"] != mtime:
        _MODELO.update(ruta=rutas.modelo_rf, mtime=mtime, modelo=joblib.load(rutas.modelo_rf))
    return _MODELO["modelo"]


def predecir(registros: pd.DataFrame, rutas: Rutas = RUTAS) -> pd.DataFrame:
    """Probabilidad de retraso y clase para uno o varios envíos."""
    modelo = cargar_modelo(rutas)
    probabilidad = modelo.predict_proba(registros[VARIABLES])[:, 1]
    votos = np.mean([arbol.predict(registros[VARIABLES].to_numpy()) for arbol in modelo.estimators_], axis=0)
    salida = registros[VARIABLES].copy()
    salida["probabilidad_retraso"] = probabilidad
    salida["prediccion"] = (probabilidad >= 0.5).astype(int)
    salida["votos_retraso"] = votos
    return salida
