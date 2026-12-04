"""Crea los índices de empleados, asistencias y permisos en MongoDB Atlas.

Sin índice, ordenar 100,000 empleados por nombre obliga a MongoDB a leerlos y ordenarlos
todos en memoria (Atlas limita esa memoria y la página falla). Con los índices solo se lee
la página pedida. create_index no hace nada si el índice ya existe: se puede repetir.

    python crear_indices.py        (o bash ejecutar.sh indices)
"""
import time

from rrhh import indices
from rrhh.db import get_db

inicio = time.perf_counter()
db = get_db()
print(f"Creando índices en la base {db.name} ...")
for coleccion, nombres in indices.crear(db).items():
    print(f"  {coleccion:12s} {', '.join(nombres)}")
print(f"Listo en {time.perf_counter() - inicio:.1f} s.")
