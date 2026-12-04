"""Orquestador de las cinco actividades y de la carga de usuarios (lo usan main.py y la web)."""
from __future__ import annotations

import os
import platform
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime

from . import almacen, configuracion as cfg
from .configuracion import RUTAS, Rutas, avisar_consola

ACTIVIDADES = {
    "datos": {"numero": 1, "nombre": "Generación de datos", "tipo": "Preparación",
              "archivos": lambda r: [r.csv_envios]},
    "random_forest": {"numero": 2, "nombre": "Random Forest", "tipo": "Aprendizaje supervisado",
                      "archivos": lambda r: [r.modelo_rf]},
    "kmeans": {"numero": 3, "nombre": "K-Means", "tipo": "Aprendizaje no supervisado",
               "archivos": lambda r: [r.modelo_kmeans, r.escalador]},
    "cnn": {"numero": 4, "nombre": "Red neuronal convolucional", "tipo": "Aprendizaje profundo",
            "archivos": lambda r: [r.modelo_cnn]},
    "verificacion": {"numero": 5, "nombre": "Verificación general", "tipo": "Control de calidad",
                     "archivos": lambda r: []},
}


def estado(rutas: Rutas = RUTAS) -> dict:
    metricas = almacen.leer_metricas(rutas)
    salida = {}
    for clave, info in ACTIVIDADES.items():
        completa = clave in metricas and all(p.exists() for p in info["archivos"](rutas))
        salida[clave] = {**{k: v for k, v in info.items() if k != "archivos"},
                         "completa": completa, "actualizado": metricas.get(clave, {}).get("actualizado")}
    return salida


def ejecutar_actividad(clave: str, rutas: Rutas = RUTAS, avisar=avisar_consola, envios: int | None = None,
                       epocas: int | None = None, datos=None):
    from . import agrupamiento, bosque_aleatorio, generacion_datos, red_convolucional, verificacion

    if clave not in ACTIVIDADES:
        raise ValueError(f"Actividad desconocida: {clave}")
    cfg.fijar_semillas()
    if clave == "datos":
        return generacion_datos.ejecutar(envios or cfg.TOTAL_ENVIOS, rutas, avisar)
    if clave == "random_forest":
        return bosque_aleatorio.entrenar(datos if datos is not None else almacen.cargar_envios(rutas), rutas, avisar)
    if clave == "kmeans":
        return agrupamiento.entrenar(datos if datos is not None else almacen.cargar_envios(rutas), rutas, avisar)
    if clave == "cnn":
        if not red_convolucional.torch_disponible():
            raise RuntimeError("PyTorch no está instalado en este intérprete: instala torch y torchvision.")
        return red_convolucional.entrenar(rutas, avisar, epocas or cfg.EPOCAS_CNN)
    return verificacion.verificar(datos, rutas, avisar,
                                  incluir_cnn=cfg.EJECUTAR_CNN and red_convolucional.torch_disponible())


def ejecutar_todo(rutas: Rutas = RUTAS, avisar=avisar_consola, envios: int | None = None,
                  cnn: bool = cfg.EJECUTAR_CNN, epocas: int | None = None) -> dict:
    from . import red_convolucional, verificacion

    inicio = time.perf_counter()
    datos = ejecutar_actividad("datos", rutas, avisar, envios=envios)
    ejecutar_actividad("random_forest", rutas, avisar, datos=datos)
    datos = ejecutar_actividad("kmeans", rutas, avisar, datos=datos)["datos"]
    incluir_cnn = cnn and red_convolucional.torch_disponible()
    if incluir_cnn:
        ejecutar_actividad("cnn", rutas, avisar, epocas=epocas)
    elif cnn:
        avisar("PyTorch no está disponible: se omite la Actividad 4.")
    resultado = verificacion.verificar(datos, rutas, avisar, incluir_cnn=incluir_cnn)
    segundos = time.perf_counter() - inicio
    registrar_entorno(rutas, segundos, len(datos))
    avisar(f"PROYECTO FINALIZADO en {segundos:.1f} s.")
    return resultado


def versiones() -> dict:
    """Versiones de Python y de las bibliotecas del intérprete actual (None si falta alguna)."""
    from importlib import metadata

    salida = {"python": platform.python_version()}
    for paquete in ("numpy", "pandas", "scikit-learn", "torch", "torchvision", "matplotlib", "seaborn",
                    "joblib", "pillow", "flask", "pymongo", "python-dotenv"):
        try:
            salida[paquete] = metadata.version(paquete).split("+")[0]
        except metadata.PackageNotFoundError:
            salida[paquete] = None
    return salida


def memoria_maxima_gb() -> float | None:
    """Memoria máxima del proceso (Linux y macOS); None donde no existe el módulo resource."""
    try:
        import resource
    except ImportError:
        return None
    maximo = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return maximo / 1024 ** 3 if platform.system() == "Darwin" else maximo / 1024 ** 2


def registrar_entorno(rutas: Rutas, segundos: float, envios: int, memoria_gb: float | None = None) -> dict:
    """Guarda en metricas.json con qué bibliotecas y en cuánto tiempo se ejecutó todo el proceso."""
    memoria_gb = memoria_maxima_gb() if memoria_gb is None else memoria_gb
    return almacen.guardar_seccion("entorno", {
        "versiones": versiones(), "sistema": f"{platform.system()} {platform.release()}",
        "procesadores": os.cpu_count(), "envios": envios, "segundos_total": round(segundos, 1),
        "memoria_max_gb": None if memoria_gb is None else round(memoria_gb, 1)}, rutas)


# ---------------------------------------------------------------------------
# Tareas en segundo plano para la interfaz web
# ---------------------------------------------------------------------------
@dataclass
class Tarea:
    actividad: str
    nombre: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:10])
    estado: str = "en_curso"
    inicio: float = field(default_factory=time.time)
    fin: float | None = None
    registro: list[str] = field(default_factory=list)
    error: str | None = None

    def como_dict(self) -> dict:
        termino = self.fin or time.time()
        return {"id": self.id, "actividad": self.actividad, "nombre": self.nombre, "estado": self.estado,
                "segundos": round(termino - self.inicio, 1), "registro": self.registro[-200:],
                "error": self.error,
                "inicio": datetime.fromtimestamp(self.inicio).strftime("%H:%M:%S")}


class GestorTareas:
    """Ejecuta una actividad a la vez en un hilo y guarda su bitácora.

    `coleccion_usuarios` es una función que devuelve la colección de MongoDB; las
    pruebas pasan una de mongomock y, si no se indica, se usa la de Atlas."""

    def __init__(self, rutas: Rutas = RUTAS, coleccion_usuarios=None):
        self.rutas = rutas
        self.coleccion_usuarios = coleccion_usuarios
        self._candado = threading.Lock()
        self.actual: Tarea | None = None
        self.historial: deque[Tarea] = deque(maxlen=12)

    def ocupado(self) -> bool:
        return self.actual is not None and self.actual.estado == "en_curso"

    def iniciar(self, actividad: str, envios: int | None = None, epocas: int | None = None,
                cantidad: int | None = None) -> Tarea:
        if actividad == "todo":
            nombre = "Ejecutar todo"
        elif actividad == "usuarios":
            nombre = f"Inserción de {cantidad or cfg.TOTAL_USUARIOS:,} usuarios"
        else:
            nombre = ACTIVIDADES[actividad]["nombre"]
        with self._candado:
            if self.ocupado():
                raise RuntimeError(f"Ya se está ejecutando «{self.actual.nombre}». Espera a que termine.")
            tarea = Tarea(actividad, nombre)
            self.actual = tarea
            self.historial.appendleft(tarea)

        def avisar(mensaje):
            tarea.registro.append(f"{datetime.now():%H:%M:%S}  {mensaje}")

        def trabajar():
            try:
                if actividad == "todo":
                    ejecutar_todo(self.rutas, avisar, envios=envios, epocas=epocas)
                elif actividad == "usuarios":
                    from . import usuarios
                    coleccion = self.coleccion_usuarios() if self.coleccion_usuarios else None
                    usuarios.ejecutar(self.rutas, avisar, cantidad, coleccion)
                else:
                    ejecutar_actividad(actividad, self.rutas, avisar, envios=envios, epocas=epocas)
                tarea.estado = "completada"
            except Exception as exc:  # se informa en la interfaz
                tarea.estado = "error"
                tarea.error = f"{type(exc).__name__}: {exc}"
                avisar(f"ERROR: {tarea.error}")
            finally:
                tarea.fin = time.time()

        threading.Thread(target=trabajar, name=f"tarea-{actividad}", daemon=True).start()
        return tarea
