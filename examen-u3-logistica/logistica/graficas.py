"""Gráficas de resultados con Matplotlib y Seaborn (se guardan como PNG).

WSL no tiene pantalla, por eso se usa el backend «Agg»: las figuras se escriben
en resultados/ y la interfaz web las muestra.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import seaborn as sns  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

TINTA = "#16302b"
TENUE = "#5f7772"
REJILLA = "#e2eae7"
VERDE = "#1f7a5f"
AMBAR = "#d68a1f"
ROJO = "#c0464a"
AZUL = "#3c6fb0"
COLORES_CLUSTER = ["#2f86a6", "#d68a1f", "#7b59b6", "#3f9b5a", "#c0464a", "#8a6d3b", "#5a6b7d", "#b5528c"]
MAPA_VERDE = LinearSegmentedColormap.from_list("verde", ["#f3f8f6", "#9fd3bf", "#1f7a5f", "#0f3d31"])
MILES = FuncFormatter(lambda v, _: f"{v:,.0f}")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": "#c9d6d2",
    "axes.labelcolor": TENUE, "xtick.color": TENUE, "ytick.color": TENUE,
    "axes.titleweight": "bold", "axes.titlesize": 11.5, "axes.titlecolor": TINTA,
    "axes.titlelocation": "left", "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": REJILLA, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 130,
})


def guardar(figura, ruta: Path) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    figura.tight_layout()
    figura.savefig(ruta, facecolor="white")
    plt.close(figura)
    return ruta


# ------------------------------------------------------------------ Actividad 1
def distribucion_retrasos(conteo: dict, ruta: Path) -> Path:
    figura, eje = plt.subplots(figsize=(5.6, 3.4))
    etiquetas = ["A tiempo (0)", "Retrasado (1)"]
    valores = [conteo.get(0, 0), conteo.get(1, 0)]
    total = sum(valores) or 1
    barras = eje.bar(etiquetas, valores, color=[VERDE, AMBAR], width=0.55)
    for barra, valor in zip(barras, valores):
        eje.text(barra.get_x() + barra.get_width() / 2, valor, f"{valor:,}\n{valor / total:.1%}",
                 ha="center", va="bottom", fontsize=9, color=TINTA)
    eje.set_ylim(0, max(valores) * 1.25)
    eje.yaxis.set_major_formatter(MILES)
    eje.set_title("Distribución de la variable objetivo «retraso»")
    eje.grid(axis="x", visible=False)
    return guardar(figura, ruta)


def histogramas(muestra, variables, descripciones, ruta: Path) -> Path:
    figura, ejes = plt.subplots(2, 3, figsize=(10.5, 5.6))
    for eje, variable in zip(ejes.ravel(), variables):
        nombre, unidad, _ = descripciones[variable]
        entero = muestra[variable].nunique() <= 25
        intervalos = np.arange(muestra[variable].min() - 0.5, muestra[variable].max() + 1.5) if entero else 30
        for clase, color, etiqueta in ((0, VERDE, "A tiempo"), (1, AMBAR, "Retrasado")):
            eje.hist(muestra.loc[muestra["retraso"] == clase, variable], bins=intervalos,
                     color=color, alpha=0.6, label=etiqueta)
        eje.set_title(f"{nombre} ({unidad})", fontsize=10)
        eje.yaxis.set_major_formatter(MILES)
    eje_tasa = ejes.ravel()[-1]
    tramos = np.linspace(0, 1500, 16)
    centros = (tramos[:-1] + tramos[1:]) / 2
    tasa = muestra.groupby(np.digitize(muestra["distancia_km"], tramos))["retraso"].mean()
    eje_tasa.plot(centros[: len(tasa)], tasa.values[: len(centros)] * 100, color=ROJO, marker="o", markersize=3)
    eje_tasa.set_title("% de retraso según distancia", fontsize=10)
    eje_tasa.set_xlabel("km")
    eje_tasa.set_ylim(0, 100)
    ejes.ravel()[0].legend(fontsize=8)
    figura.suptitle("Distribución de las variables (muestra)", x=0.01, ha="left",
                    fontweight="bold", color=TINTA)
    return guardar(figura, ruta)


# ------------------------------------------------------------------ Actividad 2
def matriz_confusion(matriz: np.ndarray, etiquetas, titulo: str, ruta: Path, tamano=(5.4, 4.4)) -> Path:
    matriz = np.asarray(matriz)
    porcentaje = matriz / matriz.sum(axis=1, keepdims=True).clip(min=1) * 100
    anotaciones = np.array([[f"{v:,}\n{p:.1f} %" for v, p in zip(fila, fila_p)]
                            for fila, fila_p in zip(matriz, porcentaje)])
    figura, eje = plt.subplots(figsize=tamano)
    sns.heatmap(porcentaje, annot=anotaciones if matriz.shape[0] <= 4 else matriz, fmt="" if matriz.shape[0] <= 4 else "d",
                cmap=MAPA_VERDE, cbar=False, linewidths=1.2, linecolor="white", ax=eje,
                xticklabels=etiquetas, yticklabels=etiquetas,
                annot_kws={"fontsize": 9 if matriz.shape[0] <= 4 else 7})
    eje.set_xlabel("Predicción")
    eje.set_ylabel("Valor real")
    eje.set_title(titulo)
    eje.grid(False)
    return guardar(figura, ruta)


def importancia_variables(nombres, valores, ruta: Path) -> Path:
    orden = np.argsort(valores)
    figura, eje = plt.subplots(figsize=(6.2, 3.3))
    eje.barh(np.array(nombres)[orden], np.array(valores)[orden], color=VERDE, height=0.6)
    for posicion, valor in enumerate(np.array(valores)[orden]):
        eje.text(valor, posicion, f"  {valor:.3f}", va="center", fontsize=8.5, color=TINTA)
    eje.set_xlim(0, max(valores) * 1.2)
    eje.set_title("Importancia de variables (Random Forest)")
    eje.grid(axis="y", visible=False)
    return guardar(figura, ruta)


def curva_roc(fpr, tpr, auc: float, ruta: Path) -> Path:
    figura, eje = plt.subplots(figsize=(4.8, 4.2))
    eje.plot(fpr, tpr, color=VERDE, linewidth=2.2, label=f"Random Forest (AUC = {auc:.3f})")
    eje.plot([0, 1], [0, 1], linestyle="--", color=TENUE, linewidth=1, label="Azar (AUC = 0.5)")
    eje.fill_between(fpr, tpr, alpha=0.08, color=VERDE)
    eje.set_xlabel("Tasa de falsos positivos")
    eje.set_ylabel("Tasa de verdaderos positivos (recall)")
    eje.set_title("Curva ROC")
    eje.legend(loc="lower right", fontsize=8.5)
    return guardar(figura, ruta)


# ------------------------------------------------------------------ Actividad 3
def _etiqueta(variable: str) -> str:
    from .configuracion import DESCRIPCION_VARIABLES
    nombre, unidad, _ = DESCRIPCION_VARIABLES.get(variable, (variable.replace("_", " "), "", ""))
    return f"{nombre} ({unidad})" if unidad else nombre


def _leyenda_abajo(eje, columnas: int):
    eje.legend(markerscale=3, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.15),
               ncol=max(1, min(3, columnas)), handletextpad=0.3, columnspacing=1.2)


def segmentacion(muestra, x, y, nombres_cluster, ruta: Path, titulo="Segmentación de envíos") -> Path:
    """Dispersión coloreada por cluster. Las variables enteras (tráfico, paquetes) se
    desplazan un poco al azar para que los puntos no queden encimados."""
    rng = np.random.default_rng(0)

    def valores(parte, columna):
        datos = parte[columna].to_numpy(dtype=float)
        if np.issubdtype(muestra[columna].dtype, np.integer):
            datos = datos + rng.uniform(-0.3, 0.3, len(datos))
        return datos

    figura, eje = plt.subplots(figsize=(7.4, 5.0))
    for k, nombre in enumerate(nombres_cluster):
        parte = muestra[muestra["cluster"] == k]
        eje.scatter(valores(parte, x), valores(parte, y), s=6, alpha=0.45, color=COLORES_CLUSTER[k % 8],
                    label=f"{k} · {nombre}", edgecolors="none")
    eje.set_xlabel(_etiqueta(x))
    eje.set_ylabel(_etiqueta(y))
    eje.set_title(titulo)
    _leyenda_abajo(eje, len(nombres_cluster))
    return guardar(figura, ruta)


def proyeccion_pca(componentes, clusters, varianza, nombres_cluster, ruta: Path) -> Path:
    figura, eje = plt.subplots(figsize=(7.4, 5.0))
    for k, nombre in enumerate(nombres_cluster):
        mascara = clusters == k
        eje.scatter(componentes[mascara, 0], componentes[mascara, 1], s=6, alpha=0.45,
                    color=COLORES_CLUSTER[k % 8], label=f"{k} · {nombre}", edgecolors="none")
    eje.set_xlabel(f"Componente 1 ({varianza[0]:.1%} de la varianza)")
    eje.set_ylabel(f"Componente 2 ({varianza[1]:.1%})")
    eje.set_title("Clusters proyectados con PCA")
    _leyenda_abajo(eje, len(nombres_cluster))
    return guardar(figura, ruta)


def metodo_codo(ks, inercias, elegido: int, ruta: Path) -> Path:
    figura, eje = plt.subplots(figsize=(5.6, 3.5))
    eje.plot(list(ks), inercias, color=AZUL, marker="o")
    indice = list(ks).index(elegido)
    eje.scatter([elegido], [inercias[indice]], s=120, facecolors="none", edgecolors=ROJO, linewidths=2,
                zorder=3, label=f"k = {elegido} (elegido)")
    eje.set_xlabel("Número de clusters k")
    eje.set_ylabel("Inercia (suma de distancias²)")
    eje.yaxis.set_major_formatter(MILES)
    eje.set_title("Método del codo")
    eje.legend(fontsize=8.5)
    return guardar(figura, ruta)


# ------------------------------------------------------------------ Actividad 4
def entrenamiento_cnn(perdidas, precision_entrenamiento, ruta: Path) -> Path:
    epocas = np.arange(1, len(perdidas) + 1)
    figura, eje = plt.subplots(figsize=(6.2, 3.5))
    eje.plot(epocas, perdidas, color=ROJO, marker="o", label="Pérdida (entropía cruzada)")
    eje.set_xlabel("Época")
    eje.set_ylabel("Pérdida promedio")
    eje.set_xticks(epocas)
    segundo = eje.twinx()
    segundo.plot(epocas, np.array(precision_entrenamiento) * 100, color=VERDE, marker="s",
                 label="Exactitud de entrenamiento")
    segundo.set_ylabel("Exactitud (%)")
    segundo.grid(False)
    segundo.spines["right"].set_visible(True)
    lineas = eje.get_lines() + segundo.get_lines()
    eje.legend(lineas, [l.get_label() for l in lineas], fontsize=8.5, loc="center right")
    eje.set_title("Entrenamiento de la CNN")
    return guardar(figura, ruta)


def muestras_cnn(imagenes, reales, predichos, ruta: Path, columnas=8) -> Path:
    filas = int(np.ceil(len(imagenes) / columnas))
    figura, ejes = plt.subplots(filas, columnas, figsize=(columnas * 1.05, filas * 1.25))
    for eje in np.atleast_1d(ejes).ravel():
        eje.axis("off")
    for eje, imagen, real, pred in zip(np.atleast_1d(ejes).ravel(), imagenes, reales, predichos):
        eje.imshow(imagen, cmap="gray")
        eje.set_title(f"{pred}", fontsize=10, color=VERDE if real == pred else ROJO, fontweight="bold")
    figura.suptitle("Predicciones sobre imágenes de prueba (verde = correcta)", x=0.01, ha="left",
                    fontsize=10, fontweight="bold", color=TINTA)
    return guardar(figura, ruta)


def prediccion_individual(imagen, real, predicho, ruta: Path) -> Path:
    figura, eje = plt.subplots(figsize=(3.6, 3.8))
    eje.imshow(imagen, cmap="gray")
    eje.set_title(f"Real: {real} | Predicho: {predicho}")
    eje.axis("off")
    return guardar(figura, ruta)
