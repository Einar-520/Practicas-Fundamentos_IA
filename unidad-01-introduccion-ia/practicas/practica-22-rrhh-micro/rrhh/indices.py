"""Índices de las tres colecciones.

Con 100,000 empleados, ordenar por nombre sin índice obliga a MongoDB a leer y ordenar todo
en memoria (Atlas limita esa memoria y la página falla). Con estos índices solo se lee la
página pedida. create_index no hace nada si el índice ya existe: se puede repetir.
"""
from __future__ import annotations

INDICES = {
    "empleados": [
        # Lista completa ordenada por nombre; _id desempata nombres repetidos al paginar
        ([("nombre", 1), ("_id", 1)], {"name": "nombre_id"}),
        # Asistencia, permisos y filtro «Activos»
        ([("activo", 1), ("nombre", 1), ("_id", 1)], {"name": "activo_nombre_id"}),
        # Filtro por departamento
        ([("departamento", 1), ("nombre", 1), ("_id", 1)], {"name": "depto_nombre_id"}),
        # Revisar que un correo no esté repetido al registrar o editar
        ([("correo", 1)], {"name": "correo"}),
    ],
    "asistencias": [
        # Un solo registro por empleado y día, aunque se pulse dos veces «Entrada»
        ([("empleado_id", 1), ("fecha", 1)], {"name": "empleado_fecha_unico", "unique": True}),
        # Asistencia de un día (panel, lista del día y reporte por rango)
        ([("fecha", 1), ("empleado_id", 1)], {"name": "fecha_empleado"}),
    ],
    "permisos": [
        ([("estado", 1), ("inicio", -1), ("_id", -1)], {"name": "estado_inicio"}),
        ([("inicio", -1), ("_id", -1)], {"name": "inicio"}),
        ([("empleado_id", 1), ("inicio", -1)], {"name": "empleado_inicio"}),
    ],
}


def crear(db) -> dict[str, list[str]]:
    """Crea los índices que falten y devuelve los nombres por colección."""
    salida = {}
    for coleccion, indices in INDICES.items():
        for campos, opciones in indices:
            db[coleccion].create_index(campos, **opciones)
        salida[coleccion] = sorted(db[coleccion].index_information())
    return salida


def descripcion() -> list[tuple[str, str, str]]:
    """(colección, nombre, campos) para la documentación y la página de reportes."""
    filas = []
    for coleccion, indices in INDICES.items():
        for campos, opciones in indices:
            texto = ", ".join(c for c, _ in campos)
            if opciones.get("unique"):
                texto += " (único)"
            filas.append((coleccion, opciones["name"], texto))
    return filas
