"""Base de prueba en memoria (mongomock) con empleados en el mismo formato que la carga masiva."""
from __future__ import annotations

import random
from datetime import date, datetime, time, timedelta

try:
    import mongomock
except ImportError:              # las pruebas se omiten si falta mongomock
    mongomock = None

HOY = date(2026, 12, 3)          # jueves: fecha fija para que las pruebas no dependan del día
EMPLEADOS = 60


def momento(hora: int, minuto: int, dia: date = HOY) -> datetime:
    return datetime.combine(dia, time(hora, minuto))


def nueva_base(empleados: int = EMPLEADOS):
    """Base con índices y empleados creados por insertar_100k.crear_empleado (el script de la carga)."""
    import insertar_100k
    from rrhh import indices

    db = mongomock.MongoClient()["rrhh_prueba"]
    indices.crear(db)
    random.seed(7)
    insertar_100k.HOY = HOY
    documentos = [insertar_100k.crear_empleado(i) for i in range(empleados)]
    for i, doc in enumerate(documentos):           # algunos casos fijos para las pruebas
        doc["activo"] = i % 10 != 9
    documentos[0].update(nombre="Anabel Quintero Solís", departamento="Ventas", activo=True,
                         fecha_ingreso=(HOY - timedelta(days=3 * 365 + 30)).isoformat(), salario_mensual=12_000.0)
    documentos[1].update(nombre="Bruno Ibarra Luna", departamento="Sistemas", activo=True,
                         fecha_ingreso=(HOY - timedelta(days=120)).isoformat())
    db.empleados.insert_many(documentos)
    return db


def empleado(db, nombre: str) -> dict:
    from rrhh.servicios.empleados import normalizar

    return normalizar(db.empleados.find_one({"nombre": nombre}))


def formulario_valido(**cambios) -> dict:
    datos = {"nombre": "Carla Méndez Ruiz", "puesto": "Contadora", "departamento": "Administración",
             "correo": "carla.mendez@empresa.mx", "telefono": "55 1234 5678", "rfc": "mera900215ab1",
             "nss": "12345678901", "turno": "Matutino", "salario": "15500", "fecha_ingreso": "2024-02-01"}
    datos.update(cambios)
    return datos
