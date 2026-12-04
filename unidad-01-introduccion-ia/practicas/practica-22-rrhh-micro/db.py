"""Compatibilidad con los scripts de la práctica.

insertar_100k.py hace «from db import get_db»; la conexión ahora vive en rrhh/db.py
(perezosa y con un solo MongoClient por proceso), así que este archivo solo la reexporta.
"""
from rrhh.db import get_db, uso_cluster_mb  # noqa: F401
