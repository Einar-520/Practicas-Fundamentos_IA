"""Actividad 3: aprendizaje no supervisado con K-Means (Bloque 4 del original).

Agrupa envíos parecidos sin usar la variable «retraso». Se estandarizan las
variables (km, kg y horas tienen escalas distintas), se entrenan 3 clusters con
10 inicializaciones y se describen sus perfiles. Se agregan el método del codo,
el coeficiente de silueta, una proyección PCA y nombres descriptivos.
"""
from __future__ import annotations

import time

import joblib
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from . import almacen, graficas
from .configuracion import (DESCRIPCION_VARIABLES, K_CODO, MUESTRA_CODO, MUESTRA_GRAFICA,
                            MUESTRA_SILUETA, N_CLUSTERS, N_INIT, OBJETIVO, RUTAS, SEMILLA,
                            VARIABLES, Rutas, avisar_consola)

_MODELOS = {"clave": None, "kmeans": None, "escalador": None}


RASGOS = {   # (valor alto, valor bajo) de cada variable
    "distancia_km": ("Larga distancia", "Corta distancia"),
    "peso_kg": ("Carga pesada", "Carga ligera"),
    "trafico": ("Tráfico alto", "Tráfico bajo"),
    "preparacion_horas": ("Preparación larga", "Preparación corta"),
    "paquetes": ("Muchos paquetes", "Pocos paquetes"),
}


def nombrar_clusters(centros_estandarizados: np.ndarray, umbral: float = 0.45) -> list[str]:
    """Nombre a partir de las variables cuyo centroide más se aleja de la media
    (medido en desviaciones estándar, porque los centroides están estandarizados)."""
    nombres = []
    for centro in centros_estandarizados:
        orden = np.argsort(-np.abs(centro))
        partes = [RASGOS[VARIABLES[i]][0 if centro[i] > 0 else 1] for i in orden[:2] if abs(centro[i]) >= umbral]
        nombres.append(" · ".join(partes) if partes else "Perfil promedio")
    return nombres


def entrenar(datos: pd.DataFrame, rutas: Rutas = RUTAS, avisar=avisar_consola,
             n_clusters: int = N_CLUSTERS, n_init: int = N_INIT, guardar_csv: bool = True) -> dict:
    avisar("ACTIVIDAD 3: K-MEANS")
    inicio = time.perf_counter()
    escalador = StandardScaler()
    X_escalado = escalador.fit_transform(datos[VARIABLES])
    modelo = KMeans(n_clusters=n_clusters, random_state=SEMILLA, n_init=n_init)
    avisar(f"Agrupando {len(datos):,} envíos en {n_clusters} clusters ({n_init} inicializaciones)…")
    etiquetas = modelo.fit_predict(X_escalado)
    datos = datos.copy()
    datos["cluster"] = etiquetas
    segundos = time.perf_counter() - inicio

    cantidad = datos["cluster"].value_counts().sort_index()
    perfil = datos.groupby("cluster")[VARIABLES + [OBJETIVO]].mean()
    perfil["porcentaje_retrasos"] = datos.groupby("cluster")[OBJETIVO].mean() * 100
    perfil["envios"] = cantidad
    nombres = nombrar_clusters(modelo.cluster_centers_)
    perfil["nombre"] = nombres
    perfil.to_csv(rutas.resultados / "perfil_clusters.csv")
    for k, fila in perfil.iterrows():
        avisar(f"  Cluster {k}: {int(fila['envios']):,} envíos · {fila['porcentaje_retrasos']:.1f} % retrasos · {fila['nombre']}")

    avisar("Calculando silueta, método del codo y PCA…")
    silueta = float(silhouette_score(X_escalado, etiquetas, sample_size=min(MUESTRA_SILUETA, len(datos)),
                                     random_state=SEMILLA))
    rng = np.random.RandomState(SEMILLA)
    indice_codo = rng.choice(len(datos), min(MUESTRA_CODO, len(datos)), replace=False)
    inercias = [float(KMeans(n_clusters=k, random_state=SEMILLA, n_init=3).fit(X_escalado[indice_codo]).inertia_)
                for k in K_CODO]
    pca = PCA(n_components=2, random_state=SEMILLA).fit(X_escalado)

    muestra_indice = rng.choice(len(datos), min(MUESTRA_GRAFICA, len(datos)), replace=False)
    muestra = datos.iloc[muestra_indice]
    graficas.segmentacion(muestra, "distancia_km", "peso_kg", nombres,
                          rutas.resultados / "segmentacion_kmeans.png")
    # Segunda gráfica: las dos variables cuyos centroides más difieren entre clusters.
    rango = modelo.cluster_centers_.max(axis=0) - modelo.cluster_centers_.min(axis=0)
    separan = [VARIABLES[i] for i in np.argsort(-rango)[:2]]
    nombre_x, nombre_y = (DESCRIPCION_VARIABLES[v][0].lower() for v in separan)
    graficas.segmentacion(muestra, separan[0], separan[1], nombres,
                          rutas.resultados / "segmentacion_separacion.png",
                          titulo=f"Segmentación: {nombre_x} contra {nombre_y}")
    (rutas.resultados / "segmentacion_preparacion.png").unlink(missing_ok=True)   # nombre anterior
    graficas.proyeccion_pca(pca.transform(X_escalado[muestra_indice]), etiquetas[muestra_indice],
                            pca.explained_variance_ratio_, nombres, rutas.resultados / "segmentacion_pca.png")
    graficas.metodo_codo(K_CODO, inercias, n_clusters, rutas.resultados / "metodo_codo.png")

    joblib.dump(modelo, rutas.modelo_kmeans)
    joblib.dump(escalador, rutas.escalador)
    if guardar_csv:
        avisar("Guardando envíos segmentados…")
        datos.to_csv(rutas.csv_segmentados, index=False)

    resultado = {
        "n_clusters": n_clusters, "n_init": n_init, "envios": int(len(datos)),
        "cantidad": {int(k): int(v) for k, v in cantidad.items()},
        "perfil": perfil.reset_index().round(4).to_dict(orient="records"),
        "nombres": nombres,
        "variables_separacion": separan,
        "rango_centros": rango,
        "centros_estandarizados": modelo.cluster_centers_,
        "centros": escalador.inverse_transform(modelo.cluster_centers_),
        "inercia": float(modelo.inertia_),
        "iteraciones": int(modelo.n_iter_),
        "silueta": silueta,
        "codo": {"k": list(K_CODO), "inercia": inercias},
        "pca_varianza": pca.explained_variance_ratio_,
        "pca_componentes": pca.components_,
        "segundos_entrenamiento": segundos,
        "segundos_total": time.perf_counter() - inicio,
    }
    almacen.guardar_seccion("kmeans", resultado, rutas)
    avisar(f"K-Means listo en {segundos:.1f} s · silueta {silueta:.3f}.")
    return {**resultado, "datos": datos}


def cargar_modelos(rutas: Rutas = RUTAS):
    if not (rutas.modelo_kmeans.exists() and rutas.escalador.exists()):
        raise FileNotFoundError("Primero ejecuta K-Means (Actividad 3).")
    clave = (rutas.modelo_kmeans.stat().st_mtime, rutas.escalador.stat().st_mtime)
    if _MODELOS["clave"] != clave:
        _MODELOS.update(clave=clave, kmeans=joblib.load(rutas.modelo_kmeans),
                        escalador=joblib.load(rutas.escalador))
    return _MODELOS["kmeans"], _MODELOS["escalador"]


def asignar(registros: pd.DataFrame, rutas: Rutas = RUTAS) -> pd.DataFrame:
    """Cluster más cercano y distancia (estandarizada) a cada centroide."""
    kmeans, escalador = cargar_modelos(rutas)
    escalado = escalador.transform(registros[VARIABLES])
    distancias = kmeans.transform(escalado)
    salida = registros[VARIABLES].copy()
    salida["cluster"] = distancias.argmin(axis=1)
    for k in range(distancias.shape[1]):
        salida[f"distancia_{k}"] = distancias[:, k]
    return salida
