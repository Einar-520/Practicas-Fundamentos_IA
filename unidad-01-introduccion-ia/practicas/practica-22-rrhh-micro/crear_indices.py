"""Crea los índices que necesita la app cuando hay muchos empleados (ej. 100,000).

Sin índice, MongoDB tiene que leer y ordenar TODOS los documentos en memoria para
mostrarlos por nombre, y Atlas solo permite 32 MB para ordenar -> error 500.
Con el índice, los nombres ya están guardados en orden y solo lee la página pedida.

Ejecutar una vez desde esta carpeta:
    ../../../.venv/bin/python crear_indices.py
create_index no hace nada si el índice ya existe, así que se puede repetir sin problema.
"""
from db import get_db

db = get_db()

# Lista de empleados ordenada por nombre (_id desempata nombres repetidos al paginar)
print(db.empleados.create_index([("nombre", 1), ("_id", 1)], name="nombre_id"))
# Asistencia y permisos: solo empleados activos, ordenados por nombre
print(db.empleados.create_index([("activo", 1), ("nombre", 1), ("_id", 1)], name="activo_nombre_id"))
# Buscar la asistencia de hoy de los empleados de la página
print(db.asistencias.create_index([("fecha", 1), ("empleado_id", 1)], name="fecha_empleado"))

print("\nÍndices en empleados:", list(db.empleados.index_information()))
