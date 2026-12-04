"""Práctica: inserción masiva de 100,000 empleados en MongoDB Atlas.

Usa la misma conexión que la app (db.py -> .env -> clúster del profesor, base rrhh_micro)
y el mismo formato de documento que datos_empleado() en app.py.

Ejecutar desde esta carpeta:
    ../../../.venv/bin/python insertar_100k.py          # 100,000 empleados
    ../../../.venv/bin/python insertar_100k.py 500      # otra cantidad

Cada documento lleva el campo "lote" para identificarlos en Atlas y, si hace falta,
borrar SOLO estos sin tocar los datos de los compañeros:
    db.empleados.delete_many({"lote": "carga_masiva_practica22"})
"""
import random
import sys
import time
import unicodedata
from datetime import date, timedelta

from db import get_db

LOTE = "carga_masiva_practica22"   # etiqueta para encontrar/borrar estos documentos
TAMANO_BLOQUE = 5_000              # documentos por cada insert_many (un viaje a Atlas)
LIMITE_MB = 400                    # el clúster gratuito (M0) tiene 512 MB en total

NOMBRES = ["Ana", "Luis", "María", "José", "Carmen", "Juan", "Lucía", "Miguel", "Sofía",
           "Carlos", "Valeria", "Jorge", "Fernanda", "Ricardo", "Daniela", "Alejandro",
           "Gabriela", "Fernando", "Paola", "Raúl", "Andrea", "Héctor", "Mariana", "Diego",
           "Karla", "Óscar", "Ximena", "Sergio", "Brenda", "Iván"]
APELLIDOS = ["García", "Hernández", "Martínez", "López", "González", "Pérez", "Rodríguez",
             "Sánchez", "Ramírez", "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Reyes",
             "Jiménez", "Torres", "Díaz", "Gutiérrez", "Ruiz", "Mendoza", "Aguilar", "Ortiz",
             "Castillo", "Romero", "Álvarez", "Chávez", "Ramos", "Herrera", "Medina"]
# departamento -> [(puesto, salario mínimo, salario máximo)]
PUESTOS = {
    "Ventas":         [("Vendedor", 8_000, 12_000), ("Gerente de ventas", 18_000, 28_000)],
    "Almacén":        [("Almacenista", 7_500, 10_000), ("Jefe de almacén", 13_000, 18_000)],
    "Administración": [("Auxiliar administrativo", 9_000, 13_000), ("Contador", 15_000, 25_000)],
    "Atención":       [("Cajero", 7_500, 9_500), ("Recepcionista", 8_000, 10_500)],
    "Sistemas":       [("Soporte técnico", 11_000, 16_000), ("Desarrollador", 18_000, 32_000)],
}
HOY = date.today()


def sin_acentos(texto):
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def crear_empleado(i):
    """Un documento con los mismos campos que guarda el formulario de la app."""
    nombre = random.choice(NOMBRES)
    ap1, ap2 = random.choice(APELLIDOS), random.choice(APELLIDOS)
    departamento = random.choice(list(PUESTOS))
    puesto, minimo, maximo = random.choice(PUESTOS[departamento])
    usuario = sin_acentos(f"{nombre}.{ap1}").lower()
    return {
        "nombre": f"{nombre} {ap1} {ap2}",
        "puesto": puesto,
        "departamento": departamento,
        "correo": f"{usuario}{i}@microempresa.mx",          # i lo hace único
        "telefono": "55" + "".join(random.choices("0123456789", k=8)),
        "salario_mensual": float(random.randrange(minimo, maximo + 1, 50)),
        "fecha_ingreso": (HOY - timedelta(days=random.randint(0, 3650))).isoformat(),
        "activo": random.random() < 0.9,                   # ~90 % activos
        "lote": LOTE,
    }


def uso_cluster_mb(client):
    """Suma datos + índices de todas las bases: es lo que Atlas M0 compara contra 512 MB
    (comprobado: Atlas bloqueó escrituras con 'using 521 MB of 512 MB' = dataSize + indexSize)."""
    total = 0
    for nombre in client.list_database_names():
        if nombre in ("admin", "local", "config"):
            continue
        s = client[nombre].command("dbStats")
        total += s.get("dataSize", 0) + s.get("indexSize", 0)
    return total / 1024 / 1024


def main():
    cantidad = int(sys.argv[1]) if len(sys.argv) > 1 else 100_000
    db = get_db()
    empleados = db["empleados"]

    # 1) No duplicar la carga si el script se ejecuta dos veces
    previos = empleados.count_documents({"lote": LOTE})
    if previos:
        print(f"Ya hay {previos:,} empleados del lote '{LOTE}'. No se inserta nada.")
        return

    # 2) Revisar que el clúster compartido tenga espacio (~250 bytes por documento)
    usado = uso_cluster_mb(db.client)
    estimado = cantidad * 250 / 1024 / 1024
    print(f"Clúster usado: {usado:.1f} MB | esta carga: ~{estimado:.1f} MB")
    if usado + estimado > LIMITE_MB:
        print("Se pasaría del límite de seguridad; no se inserta nada.")
        return

    # 3) Insertar en bloques: cada insert_many manda 5,000 documentos en un solo viaje
    print(f"Insertando {cantidad:,} empleados en {db.name}.empleados ...")
    inicio = time.perf_counter()
    insertados = 0
    while insertados < cantidad:
        n = min(TAMANO_BLOQUE, cantidad - insertados)
        bloque = [crear_empleado(insertados + k) for k in range(n)]
        resultado = empleados.insert_many(bloque, ordered=False)
        insertados += len(resultado.inserted_ids)
        print(f"  {insertados:>7,} / {cantidad:,}")
    segundos = time.perf_counter() - inicio

    # 4) Comprobar contra Atlas
    en_atlas = empleados.count_documents({"lote": LOTE})
    print(f"Listo: {en_atlas:,} documentos del lote en Atlas, "
          f"{segundos:.1f} s ({insertados / segundos:,.0f} docs/s)")
    print("Ejemplo:", empleados.find_one({"lote": LOTE}, {"_id": 0}))


if __name__ == "__main__":
    main()
