"""Configuración general del sistema (Bloque 1 del programa original).

Reúne constantes, rutas y semillas. Los valores del profesor se conservan:
semilla 42, 1,000,000 de envíos, los cinco coeficientes de la puntuación de
riesgo y los hiperparámetros de Random Forest, K-Means y la CNN.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parent.parent

EMPRESA = "Logística Mexicana S.A. de C.V."
SISTEMA = "Sistema Inteligente de Distribución"
MARCA = "LogiMex IA"
PUERTO = int(os.getenv("LOGISTICA_PUERTO", "5310"))

SEMILLA = 42
TOTAL_ENVIOS = int(os.getenv("LOGISTICA_ENVIOS", "1000000"))
MINIMO_ENVIOS = 1_000
MAXIMO_ENVIOS = 3_000_000

# False permite trabajar primero con las actividades 1, 2 y 3.
EJECUTAR_CNN = os.getenv("LOGISTICA_CNN", "1") != "0"

# ---------------------------------------------------------------------------
# Actividad 1: variables y regla de generación
# ---------------------------------------------------------------------------
VARIABLES = ["distancia_km", "peso_kg", "trafico", "preparacion_horas", "paquetes"]
OBJETIVO = "retraso"

DESCRIPCION_VARIABLES = {
    "distancia_km": ("Distancia", "km", "Distancia del centro de distribución al destino."),
    "peso_kg": ("Peso", "kg", "Peso total del envío."),
    "trafico": ("Tráfico", "nivel 1–10", "Congestión vial estimada en la ruta."),
    "preparacion_horas": ("Preparación", "h", "Tiempo de surtido y empaque en almacén."),
    "paquetes": ("Paquetes", "piezas", "Número de bultos del envío."),
}
# (mínimo, máximo, entero) tal como se generan en el programa original
RANGOS = {
    "distancia_km": (1.0, 1500.0, False),
    "peso_kg": (0.1, 40.0, False),
    "trafico": (1, 10, True),
    "preparacion_horas": (0.1, 12.0, False),
    "paquetes": (1, 20, True),
}
# puntuacion = -3.8 + 0.85(d/100) + 0.32(t-5) + 0.55(p-2) + 0.08((w-20)/5) + 0.18(k-2)
INTERCEPTO = -3.8
COEFICIENTES = {
    "distancia_km": (0.85, 0.0, 100.0),       # (coeficiente, centro, escala)
    "trafico": (0.32, 5.0, 1.0),
    "preparacion_horas": (0.55, 2.0, 1.0),
    "peso_kg": (0.08, 20.0, 5.0),
    "paquetes": (0.18, 2.0, 1.0),
}
ETIQUETAS_CLASE = ["A tiempo", "Retrasado"]

# ---------------------------------------------------------------------------
# Actividad 2: Random Forest (hiperparámetros del profesor)
# ---------------------------------------------------------------------------
PROPORCION_PRUEBA = 0.20
PARAMETROS_RF = {
    "n_estimators": 100,
    "max_depth": 18,
    "min_samples_split": 10,
    "min_samples_leaf": 5,
    "class_weight": "balanced",
    "random_state": SEMILLA,
    "n_jobs": -1,
}

# ---------------------------------------------------------------------------
# Actividad 3: K-Means
# ---------------------------------------------------------------------------
N_CLUSTERS = 3
N_INIT = 10
MUESTRA_GRAFICA = 15_000
MUESTRA_SILUETA = 20_000
MUESTRA_CODO = 100_000
K_CODO = range(1, 9)

# ---------------------------------------------------------------------------
# Actividad 4: CNN sobre MNIST
# ---------------------------------------------------------------------------
EPOCAS_CNN = int(os.getenv("LOGISTICA_EPOCAS", "5"))
LOTE_ENTRENAMIENTO = 128
LOTE_PRUEBA = 256
TASA_APRENDIZAJE = 0.001
MEDIA_MNIST = 0.1307
DESVIACION_MNIST = 0.3081

# ---------------------------------------------------------------------------
# Módulo de usuarios: carga masiva en MongoDB Atlas
# ---------------------------------------------------------------------------
# Las credenciales se leen de examen-u3-logistica/.env (MONGO_USER, MONGO_PASSWORD,
# MONGO_CLUSTER o MONGODB_URI); el archivo no se versiona.
ARCHIVO_ENV = RAIZ / ".env"
TOTAL_USUARIOS = 100_000
BLOQUE_USUARIOS = 5_000          # documentos por insert_many (un viaje a Atlas)
LOTE_USUARIOS = "carga_masiva_logistica"
BASE_MONGO = os.getenv("LOGISTICA_DB", "logistica_ia")
COLECCION_USUARIOS = "usuarios"
LIMITE_ATLAS_MB = 400            # margen de seguridad: el clúster gratuito (M0) admite 512 MB
BYTES_POR_USUARIO = 450          # documento + índices: 100,000 usuarios ocuparon 43 MB en Atlas
USUARIOS_POR_PAGINA = 25
TIEMPO_ESPERA_MONGO_MS = 6_000


@dataclass(frozen=True)
class Rutas:
    """Ubicación de datos, modelos y resultados (se puede cambiar en pruebas)."""
    base: Path

    @property
    def datos(self) -> Path:
        return self.base / "datos"

    @property
    def modelos(self) -> Path:
        return self.base / "modelos"

    @property
    def resultados(self) -> Path:
        return self.base / "resultados"

    @property
    def mnist(self) -> Path:
        return Path(os.getenv("LOGISTICA_MNIST", str(self.datos / "MNIST")))

    @property
    def csv_envios(self) -> Path:
        return self.datos / "envios_logistica.csv"

    @property
    def csv_segmentados(self) -> Path:
        return self.resultados / "envios_segmentados.csv"

    @property
    def modelo_rf(self) -> Path:
        return self.modelos / "random_forest.joblib"

    @property
    def modelo_kmeans(self) -> Path:
        return self.modelos / "kmeans.joblib"

    @property
    def escalador(self) -> Path:
        return self.modelos / "escalador.joblib"

    @property
    def modelo_cnn(self) -> Path:
        return self.modelos / "cnn_logistica.pth"

    @property
    def metricas(self) -> Path:
        return self.resultados / "metricas.json"

    def crear_carpetas(self):
        for carpeta in (self.datos, self.modelos, self.resultados):
            carpeta.mkdir(parents=True, exist_ok=True)


RUTAS = Rutas(Path(os.getenv("LOGISTICA_BASE", str(RAIZ))))


def fijar_semillas(semilla: int = SEMILLA):
    np.random.seed(semilla)
    try:
        import torch
        torch.manual_seed(semilla)
    except ImportError:
        pass


def avisar_consola(mensaje: str):
    print(mensaje, flush=True)
