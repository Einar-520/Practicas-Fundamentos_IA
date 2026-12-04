"""Rutas de la interfaz web: páginas, API JSON y archivos generados.

Las páginas solo leen resultados ya calculados (metricas.json y PNG); el
entrenamiento se lanza por la API y corre en un hilo del GestorTareas.
"""
from __future__ import annotations

import binascii
import hmac
import json
import math

import pandas as pd
from flask import (Blueprint, abort, current_app, jsonify, render_template, request,
                   send_from_directory, session)

from logistica import agrupamiento, almacen, bosque_aleatorio, pipeline, red_convolucional, usuarios
from logistica import configuracion as cfg
from logistica.generacion_datos import probabilidad_teorica, puntuacion_riesgo

try:
    from pymongo.errors import PyMongoError
except ImportError:   # sin pymongo la página de usuarios explica qué instalar
    class PyMongoError(Exception):
        pass

bp = Blueprint("web", __name__)

IMAGENES = {
    "distribucion_retrasos.png", "distribuciones_variables.png", "matriz_confusion.png",
    "importancia_variables.png", "curva_roc.png", "segmentacion_kmeans.png",
    "segmentacion_separacion.png", "segmentacion_pca.png", "metodo_codo.png",
    "entrenamiento_cnn.png", "muestras_cnn.png", "matriz_confusion_cnn.png", "prediccion_cnn.png",
}
DESCARGAS = {"perfil_clusters.csv", "importancia_variables.csv", "metricas.json"}
DOCUMENTOS = {"Manual_Tecnico.pdf", "Manual_Usuario.pdf"}

# Envíos de ejemplo para el formulario de predicción
EJEMPLOS = {
    "local": {"titulo": "Entrega local", "distancia_km": 35, "peso_kg": 3.5, "trafico": 3,
              "preparacion_horas": 1.0, "paquetes": 1},
    "regional": {"titulo": "Ruta regional", "distancia_km": 380, "peso_kg": 12, "trafico": 5,
                 "preparacion_horas": 2.5, "paquetes": 4},
    "foraneo": {"titulo": "Foráneo saturado", "distancia_km": 1350, "peso_kg": 32, "trafico": 9,
                "preparacion_horas": 8, "paquetes": 15},
}
# Acción sugerida para la variable que más empuja el riesgo
ACCIONES = {
    "distancia_km": "Despachar desde el centro de distribución más cercano o usar servicio exprés.",
    "trafico": "Reprogramar la salida fuera de la hora pico o tomar una ruta alterna.",
    "preparacion_horas": "Priorizar el surtido y el empaque en el almacén.",
    "peso_kg": "Asignar una unidad con mayor capacidad de carga.",
    "paquetes": "Consolidar bultos para agilizar la carga y la entrega.",
}
CAPAS_CNN = [
    ("Entrada", "Imagen en escala de grises", "1 × 28 × 28", 0),
    ("Conv2d 3×3 + ReLU", "32 filtros, padding 1", "32 × 28 × 28", 320),
    ("MaxPool 2×2", "Reduce a la mitad", "32 × 14 × 14", 0),
    ("Conv2d 3×3 + ReLU", "64 filtros, padding 1", "64 × 14 × 14", 18_496),
    ("MaxPool 2×2", "Reduce a la mitad", "64 × 7 × 7", 0),
    ("Flatten", "Aplana el mapa de rasgos", "3 136", 0),
    ("Linear + ReLU", "Capa oculta", "128", 401_536),
    ("Linear", "Un valor por dígito (0–9)", "10", 1_290),
]
MODULOS = [
    ("logistica/configuracion.py", "Bloque 1", "Constantes, rutas, semillas e hiperparámetros."),
    ("logistica/generacion_datos.py", "Actividad 1", "Genera los envíos con la regla sigmoide del original."),
    ("logistica/bosque_aleatorio.py", "Actividad 2", "Entrena, evalúa y usa el Random Forest."),
    ("logistica/agrupamiento.py", "Actividad 3", "K-Means, silueta, codo, PCA y nombres de clusters."),
    ("logistica/red_convolucional.py", "Actividad 4", "CNN en PyTorch y lectura de dígitos dibujados."),
    ("logistica/verificacion.py", "Actividad 5", "Las 4 validaciones originales y 12 adicionales."),
    ("logistica/usuarios.py", "Usuarios", "Inserta 100,000 usuarios en MongoDB Atlas por bloques y los consulta."),
    ("logistica/pipeline.py", "Orquestación", "Ejecuta las actividades y las tareas en segundo plano."),
    ("logistica/almacen.py", "Persistencia", "metricas.json y lectura de CSV con caché."),
    ("logistica/graficas.py", "Visualización", "Gráficas de matplotlib y seaborn."),
    ("web/rutas.py", "Presentación", "Páginas, API JSON y descarga de archivos."),
    ("main.py", "Consola", "Ejecuta las cinco actividades como el programa original."),
    ("app.py", "Web", "Inicia el servidor Flask."),
]


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------
def _rutas() -> cfg.Rutas:
    return current_app.config["RUTAS"]


def _gestor() -> pipeline.GestorTareas:
    return current_app.extensions["gestor"]


def _coleccion_usuarios():
    fabrica = current_app.extensions.get("usuarios")
    return fabrica() if fabrica else usuarios.coleccion()


def _error(mensaje: str, codigo: int = 400):
    return jsonify(ok=False, mensaje=mensaje), codigo


def _csrf_invalido():
    enviado = request.headers.get("X-CSRF-Token", "")
    esperado = session.get("csrf", "")
    if not esperado or not hmac.compare_digest(enviado, esperado):
        return _error("La sesión expiró. Recarga la página e inténtalo de nuevo.", 403)
    return None


def _desactualizadas(metricas: dict) -> set[str]:
    """Secciones calculadas antes que los datos de los que dependen."""
    fecha = {k: v.get("actualizado", "") for k, v in metricas.items()}
    viejas = {k for k in ("random_forest", "kmeans") if k in fecha and fecha[k] < fecha.get("datos", "")}
    if "verificacion" in fecha and any(fecha[k] > fecha["verificacion"]
                                       for k in ("datos", "random_forest", "kmeans", "cnn") if k in fecha):
        viejas.add("verificacion")
    return viejas


def _contexto(**extra) -> dict:
    rutas, gestor = _rutas(), _gestor()
    metricas = almacen.leer_metricas(rutas)
    return {"m": metricas, "estado": pipeline.estado(rutas), "viejas": _desactualizadas(metricas),
            "tarea": gestor.actual.como_dict() if gestor.actual else None,
            "torch": red_convolucional.torch_disponible(), **extra}


def _entero(valor, nombre: str, minimo: int, maximo: int) -> int | None:
    if valor in (None, ""):
        return None
    try:
        numero = int(str(valor).replace(",", "").replace("_", "").strip())
    except ValueError:
        raise ValueError(f"«{nombre}» debe ser un número entero.") from None
    if not minimo <= numero <= maximo:
        raise ValueError(f"«{nombre}» debe estar entre {minimo:,} y {maximo:,}.")
    return numero


def validar_envio(datos: dict) -> dict:
    """Convierte y valida las cinco variables de un envío capturado en la web."""
    envio = {}
    for variable in cfg.VARIABLES:
        nombre, unidad, _ = cfg.DESCRIPCION_VARIABLES[variable]
        minimo, maximo, es_entero = cfg.RANGOS[variable]
        try:
            valor = float(str(datos.get(variable, "")).replace(",", "."))
        except ValueError:
            raise ValueError(f"«{nombre}» debe ser un número.") from None
        if not math.isfinite(valor):
            raise ValueError(f"«{nombre}» debe ser un número.")
        if es_entero and not valor.is_integer():
            raise ValueError(f"«{nombre}» debe ser un número entero.")
        if not minimo <= valor <= maximo:
            raise ValueError(f"«{nombre}» debe estar entre {minimo:g} y {maximo:g} {unidad}.")
        envio[variable] = int(valor) if es_entero else valor
    return envio


def ajustar_a_proporcion(probabilidad: float, proporcion: float) -> float:
    """El bosque se entrenó con class_weight="balanced" (como si hubiera 50 % de cada
    clase). Se corrigen sus momios con la proporción real de retrasos:
    momios_reales = momios_equilibrados · π / (1 − π)."""
    if probabilidad <= 0 or probabilidad >= 1 or not 0 < proporcion < 1:
        return probabilidad
    momios = probabilidad / (1 - probabilidad) * proporcion / (1 - proporcion)
    return momios / (1 + momios)


def contribuciones(envio: dict) -> list[dict]:
    """Aporte de cada variable a la puntuación de la regla de generación."""
    salida = []
    for variable, (coeficiente, centro, escala) in cfg.COEFICIENTES.items():
        aporte = coeficiente * (envio[variable] - centro) / escala
        salida.append({"variable": variable, "nombre": cfg.DESCRIPCION_VARIABLES[variable][0],
                       "aporte": round(aporte, 4)})
    return sorted(salida, key=lambda c: -abs(c["aporte"]))


# ---------------------------------------------------------------------------
# Páginas
# ---------------------------------------------------------------------------
@bp.get("/")
def panel():
    return render_template("panel.html", **_contexto())


@bp.get("/datos")
def datos():
    return render_template("datos.html", **_contexto())


@bp.get("/random-forest")
def random_forest():
    return render_template("random_forest.html", ejemplos=EJEMPLOS, **_contexto())


@bp.get("/kmeans")
def kmeans():
    return render_template("kmeans.html", **_contexto())


@bp.get("/cnn")
def cnn():
    return render_template("cnn.html", capas=CAPAS_CNN, **_contexto())


@bp.get("/verificacion")
def verificacion():
    return render_template("verificacion.html", **_contexto())


@bp.get("/usuarios")
def usuarios_pagina():
    texto = request.args.get("q", "").strip()[:80]
    tipo = request.args.get("tipo", "")
    tipo = tipo if tipo in usuarios.TIPOS else ""
    try:
        pagina = max(1, int(request.args.get("pagina", 1)))
    except ValueError:
        pagina = 1
    consulta, error, sin_configuracion = None, None, False
    try:
        consulta = usuarios.buscar(_coleccion_usuarios(), texto, tipo, pagina)
    except usuarios.ConfiguracionFaltante as exc:
        error, sin_configuracion = str(exc), True
    except ImportError:
        error, sin_configuracion = 'Falta la biblioteca pymongo: instálala con python -m pip install "pymongo[srv]".', True
    except PyMongoError as exc:
        error = ("No se pudo consultar MongoDB Atlas. Revisa la conexión a internet y que tu IP esté "
                 f"autorizada en Network Access ({type(exc).__name__}).")
    contexto = _contexto()
    ejemplo = contexto["m"].get("usuarios", {}).get("ejemplo")
    return render_template(
        "usuarios.html", consulta=consulta, error_mongo=error, sin_configuracion=sin_configuracion,
        texto=texto, tipo=tipo, tipos=usuarios.TIPOS, ciudades=len({c[0] for c in usuarios.CIUDADES}),
        numeros=ventana_paginas(consulta["pagina"], consulta["paginas"]) if consulta else [],
        ejemplo_json=json.dumps(ejemplo, indent=2, ensure_ascii=False) if ejemplo else None, **contexto)


def ventana_paginas(pagina: int, paginas: int, vecinas: int = 2) -> list[int | None]:
    """Números de página a mostrar: la primera, la última y las cercanas; None marca un hueco."""
    numeros = sorted({1, paginas, *range(max(1, pagina - vecinas), min(paginas, pagina + vecinas) + 1)})
    salida: list[int | None] = []
    for numero in numeros:
        if salida and numero - salida[-1] > 1:
            salida.append(None)
        salida.append(numero)
    return salida


@bp.get("/documentacion")
def documentacion():
    rutas = _rutas()
    modulos = []
    for archivo, bloque, descripcion in MODULOS:
        ruta = cfg.RAIZ / archivo
        lineas = len(ruta.read_text(encoding="utf-8").splitlines()) if ruta.exists() else 0
        modulos.append({"archivo": archivo, "bloque": bloque, "descripcion": descripcion, "lineas": lineas})
    manuales = {nombre: (cfg.RAIZ / "docs" / nombre).exists() for nombre in DOCUMENTOS}
    return render_template("documentacion.html", modulos=modulos, manuales=manuales,
                           base=rutas.base, **_contexto())


# ---------------------------------------------------------------------------
# Archivos
# ---------------------------------------------------------------------------
@bp.get("/resultados/<nombre>")
def resultado(nombre: str):
    if nombre not in IMAGENES | DESCARGAS:
        abort(404)
    return send_from_directory(_rutas().resultados, nombre, max_age=0,
                               as_attachment=nombre in DESCARGAS)


@bp.get("/documentos/<nombre>")
def documento(nombre: str):
    if nombre not in DOCUMENTOS:
        abort(404)
    return send_from_directory(cfg.RAIZ / "docs", nombre, max_age=0)


# ---------------------------------------------------------------------------
# API: tareas en segundo plano
# ---------------------------------------------------------------------------
@bp.post("/api/tareas")
def api_iniciar_tarea():
    if (respuesta := _csrf_invalido()):
        return respuesta
    datos = request.get_json(silent=True) or {}
    actividad = datos.get("actividad")
    if actividad not in ("todo", "usuarios") and actividad not in pipeline.ACTIVIDADES:
        return _error("Actividad desconocida.")
    if actividad == "cnn" and not red_convolucional.torch_disponible():
        return _error("PyTorch no está instalado en este entorno: la CNN no se puede entrenar.", 409)
    try:
        envios = _entero(datos.get("envios"), "Envíos", cfg.MINIMO_ENVIOS, cfg.MAXIMO_ENVIOS)
        epocas = _entero(datos.get("epocas"), "Épocas", 1, 20)
        cantidad = _entero(datos.get("cantidad"), "Usuarios", 100, 200_000)
    except ValueError as exc:
        return _error(str(exc))
    try:
        tarea = _gestor().iniciar(actividad, envios=envios, epocas=epocas, cantidad=cantidad)
    except RuntimeError as exc:
        return _error(str(exc), 409)
    return jsonify(ok=True, tarea=tarea.como_dict()), 202


@bp.get("/api/tareas/actual")
def api_tarea_actual():
    tarea = _gestor().actual
    return jsonify(ok=True, tarea=tarea.como_dict() if tarea else None)


@bp.get("/api/estado")
def api_estado():
    return jsonify(ok=True, estado=pipeline.estado(_rutas()))


# ---------------------------------------------------------------------------
# API: predicción de retraso (Random Forest + K-Means + regla original)
# ---------------------------------------------------------------------------
@bp.post("/api/prediccion")
def api_prediccion():
    if (respuesta := _csrf_invalido()):
        return respuesta
    try:
        envio = validar_envio(request.get_json(silent=True) or {})
    except ValueError as exc:
        return _error(str(exc))
    rutas = _rutas()
    metricas = almacen.leer_metricas(rutas)
    registro = pd.DataFrame([envio])[cfg.VARIABLES]
    aportes = contribuciones(envio)
    salida = {"ok": True, "envio": envio, "contribuciones": aportes,
              "puntuacion": float(puntuacion_riesgo(registro)[0]),
              "teorica": float(probabilidad_teorica(registro)[0]), "rf": None, "cluster": None, "avisos": []}
    try:
        fila = bosque_aleatorio.predecir(registro, rutas).iloc[0]
        clase = int(fila["prediccion"])
        probabilidad = float(fila["probabilidad_retraso"])
        proporcion = metricas.get("datos", {}).get("porcentaje_retrasos", 0) / 100
        salida["rf"] = {"probabilidad": probabilidad, "prediccion": clase,
                        "etiqueta": cfg.ETIQUETAS_CLASE[clase], "votos": float(fila["votos_retraso"]),
                        "ajustada": ajustar_a_proporcion(probabilidad, proporcion), "proporcion": proporcion}
    except FileNotFoundError as exc:
        salida["avisos"].append(str(exc))
    try:
        fila = agrupamiento.asignar(registro, rutas).iloc[0]
        numero = int(fila["cluster"])
        km = metricas.get("kmeans", {})
        perfil = next((p for p in km.get("perfil", []) if int(p["cluster"]) == numero), {})
        salida["cluster"] = {"numero": numero, "nombre": perfil.get("nombre", f"Cluster {numero}"),
                             "retrasos": perfil.get("porcentaje_retrasos"),
                             "distancia": float(fila[f"distancia_{numero}"])}
    except FileNotFoundError as exc:
        salida["avisos"].append(str(exc))
    riesgo = salida["rf"]["probabilidad"] if salida["rf"] else salida["teorica"]
    salida["acciones"] = ([ACCIONES[c["variable"]] for c in aportes if c["aporte"] > 0][:2]
                          if riesgo >= 0.5 else [])
    return jsonify(salida)


# ---------------------------------------------------------------------------
# API: CNN (código postal dibujado y muestras de MNIST)
# ---------------------------------------------------------------------------
@bp.post("/api/cnn/prediccion")
def api_cnn_prediccion():
    if (respuesta := _csrf_invalido()):
        return respuesta
    if not red_convolucional.torch_disponible():
        return _error("PyTorch no está instalado en este entorno.", 503)
    imagenes = (request.get_json(silent=True) or {}).get("imagenes")
    if not isinstance(imagenes, list) or not 1 <= len(imagenes) <= 10:
        return _error("Envía entre 1 y 10 imágenes.")
    procesadas = []
    for posicion, texto in enumerate(imagenes, start=1):
        if not isinstance(texto, str):
            return _error(f"La imagen {posicion} no es válida.")
        try:
            procesadas.append(red_convolucional.preprocesar(red_convolucional.decodificar_imagen(texto)))
        except (ValueError, binascii.Error, OSError):
            return _error(f"La imagen {posicion} no es válida.")
    validas = [p for p in procesadas if p is not None]
    if not validas:
        return _error("Dibuja al menos un dígito.")
    try:
        predicciones = iter(red_convolucional.predecir_imagenes(validas, _rutas()))
    except FileNotFoundError as exc:
        return _error(str(exc), 409)
    resultados = []
    for imagen in procesadas:
        if imagen is None:
            resultados.append(None)
            continue
        resultado = next(predicciones)
        resultado["vista"] = red_convolucional.imagen_a_png_base64(imagen, escala=3)
        resultados.append(resultado)
    codigo = "".join(str(r["digito"]) if r else "·" for r in resultados)
    return jsonify(ok=True, codigo=codigo, resultados=resultados)


@bp.get("/api/cnn/muestras")
def api_cnn_muestras():
    if not red_convolucional.torch_disponible():
        return _error("PyTorch no está instalado en este entorno.", 503)
    rutas = _rutas()
    try:
        imagenes, reales = red_convolucional.muestras_prueba(5, None, rutas)
        predicciones = red_convolucional.predecir_imagenes(imagenes, rutas)
    except FileNotFoundError as exc:
        return _error(str(exc), 409)
    except RuntimeError:
        return _error("No se encontró el conjunto MNIST en datos/MNIST.", 409)
    resultados = [{**p, "real": real, "vista": red_convolucional.imagen_a_png_base64(img, escala=3)}
                  for img, real, p in zip(imagenes, reales, predicciones)]
    return jsonify(ok=True, resultados=resultados,
                   codigo="".join(str(r["digito"]) for r in resultados),
                   real="".join(str(r) for r in reales))
