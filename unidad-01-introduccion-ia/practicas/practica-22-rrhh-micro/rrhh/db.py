"""Conexión perezosa a MongoDB Atlas.

Nada se conecta al importar este módulo: el cliente se crea la primera vez que alguien
pide la base (get_db) y después se reutiliza. Así las pruebas pueden importar la app sin
internet y pasarle una base de mongomock.

Variables del .env (se busca primero en la práctica y luego en la carpeta superior):
  MONGODB_URI                              cadena completa; si existe se usa tal cual
  MONGO_USER, MONGO_PASSWORD, MONGO_CLUSTER  partes de la cadena (como en las otras prácticas)
  RRHH_DB o MONGODB_DB                     nombre de la base (rrhh_micro por omisión)
"""
from __future__ import annotations

import os
import threading
from urllib.parse import quote_plus

from . import config as cfg

_candado = threading.Lock()
_cliente = None
_env_cargado = False


class ConfiguracionFaltante(RuntimeError):
    """El .env no tiene los datos para conectarse a Atlas."""


def cargar_env() -> None:
    global _env_cargado
    if _env_cargado:
        return
    try:
        from dotenv import load_dotenv
    except ImportError:          # python-dotenv es opcional si las variables ya están en el entorno
        load_dotenv = None
    for ruta in cfg.ARCHIVOS_ENV:
        if ruta.exists() and load_dotenv:
            load_dotenv(ruta)
            break
    _env_cargado = True


def uri() -> str:
    cargar_env()
    if os.getenv("MONGODB_URI"):
        return os.environ["MONGODB_URI"]
    partes = {n: os.getenv(n) for n in ("MONGO_USER", "MONGO_PASSWORD", "MONGO_CLUSTER")}
    faltan = [n for n, v in partes.items() if not v]
    if faltan:
        buscadas = ", ".join(str(r) for r in cfg.ARCHIVOS_ENV)
        raise ConfiguracionFaltante(f"Faltan {', '.join(faltan)} en el .env (se buscó en: {buscadas}).")
    # quote_plus codifica los caracteres especiales de la contraseña (@ : / # …)
    return (f"mongodb+srv://{quote_plus(partes['MONGO_USER'])}:{quote_plus(partes['MONGO_PASSWORD'])}"
            f"@{partes['MONGO_CLUSTER']}/?retryWrites=true&w=majority&appName=rrhh-micro")


def cliente():
    """Un solo MongoClient por proceso: maneja su propio grupo de conexiones y es seguro entre hilos."""
    global _cliente
    with _candado:
        if _cliente is None:
            from pymongo import MongoClient
            _cliente = MongoClient(uri(), serverSelectionTimeoutMS=cfg.TIEMPO_ESPERA_MS, tz_aware=False)
        return _cliente


def get_db():
    """Base de RRHH. Mantiene el nombre del db.py original (insertar_100k.py lo usa)."""
    cargar_env()
    return cliente()[cfg.base_de_datos()]


def uso_cluster_mb(client) -> float | None:
    """Datos + índices de todas las bases: es lo que Atlas M0 compara contra los 512 MB."""
    try:
        total = 0
        for nombre in client.list_database_names():
            if nombre in ("admin", "local", "config"):
                continue
            s = client[nombre].command("dbStats")
            total += s.get("dataSize", 0) + s.get("indexSize", 0)
        return total / 1024 ** 2
    except Exception:            # mongomock o permisos insuficientes
        return None
