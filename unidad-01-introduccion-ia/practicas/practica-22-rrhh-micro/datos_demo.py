"""Datos de ejemplo para probar asistencia, permisos y reportes (y para las capturas del manual).

    python datos_demo.py            asistencias de los últimos 15 días hábiles y de hoy, y 24 solicitudes
    python datos_demo.py --borrar   borra solo lo que creó este script (campo lote = "demo_manual")

No modifica a los 100,000 empleados: solo agrega documentos a asistencias y permisos, todos con
el campo lote para poder borrarlos. Se puede ejecutar dos veces: el índice único (empleado, fecha)
descarta las asistencias repetidas y las solicitudes solo se crean si no existen.
"""
from __future__ import annotations

import random
import sys
from datetime import datetime, timedelta

from rrhh import config as cfg
from rrhh import indices
from rrhh.db import get_db
from rrhh.servicios import asistencia as svc_asistencia
from rrhh.servicios import permisos as svc_permisos
from rrhh.utilidades import ahora, dias_habiles

EMPLEADOS = 120          # los primeros activos por nombre: son los que aparecen en las primeras páginas
DIAS = 15                # días hábiles anteriores a hoy
SEMILLA = 22


def dias_previos(hoy, cantidad):
    dia, salida = hoy, []
    while len(salida) < cantidad:
        dia -= timedelta(days=1)
        if dia.weekday() in cfg.DIAS_LABORALES:
            salida.append(dia)
    return sorted(salida)


def hora_entrada(rng, inicio, dia):
    """La mayoría llega entre 15 min antes y 8 min después; algunos llegan tarde."""
    retraso = rng.gauss(-4, 6) if rng.random() > 0.08 else rng.uniform(12, 45)
    base = datetime.combine(dia, inicio)
    return base + timedelta(minutes=round(retraso))


def crear_asistencias(db, empleados, hoy, momento, rng):
    from pymongo.errors import BulkWriteError

    documentos = []
    ids = [e["_id"] for e in empleados]
    con_permiso = {(p["empleado_id"], p["inicio"], p["fin"])
                   for p in db.permisos.find({"empleado_id": {"$in": ids}, "estado": "Aprobado"})}
    for dia in dias_previos(hoy, DIAS) + [hoy]:
        for e in empleados:
            if rng.random() < 0.05:                       # ausencia sin aviso
                continue
            if any(eid == e["_id"] and ini <= dia.isoformat() <= fin for eid, ini, fin in con_permiso):
                continue                                  # tiene vacaciones, permiso o incapacidad aprobados
            _, inicio, fin = svc_asistencia.turno(e)
            entrada = hora_entrada(rng, inicio, dia)
            if dia == hoy and (entrada > momento or rng.random() < 0.15):
                continue                                  # hoy: aún no llega o no ha checado
            doc = svc_asistencia.documento_entrada(e, entrada, lote=cfg.LOTE_DEMO)
            salida = datetime.combine(dia, fin) + timedelta(minutes=round(rng.uniform(-6, 35)))
            if dia < hoy or (salida <= momento and rng.random() < 0.6):
                doc["salida"] = salida.strftime("%H:%M")
                doc["minutos_trabajados"] = int((salida - entrada).total_seconds() // 60)
            documentos.append(doc)
    try:
        return len(db.asistencias.insert_many(documentos, ordered=False).inserted_ids)
    except BulkWriteError as error:                       # ya existían (se ejecutó antes)
        return error.details.get("nInserted", 0)


def crear_permisos(db, empleados, hoy, rng):
    if db.permisos.count_documents({"lote": cfg.LOTE_DEMO}):
        return 0
    plan = ([("Vacaciones", "Pendiente", 6, 4), ("Permiso", "Pendiente", 2, 1), ("Incapacidad", "Pendiente", 0, 2)] * 3
            + [("Vacaciones", "Aprobado", -8, 5), ("Permiso", "Aprobado", -3, 1), ("Incapacidad", "Aprobado", -1, 3),
               ("Vacaciones", "Aprobado", 12, 5)] * 3
            + [("Vacaciones", "Rechazado", 3, 10), ("Permiso", "Rechazado", 1, 2)] * 2
            + [("Permiso", "Aprobado", 0, 1), ("Incapacidad", "Aprobado", -2, 2)])
    motivos = {"Vacaciones": ["Viaje familiar", "Descanso de fin de año", "Boda de un familiar", ""],
               "Permiso": ["Trámite personal", "Cita médica", "Mudanza", "Asunto escolar de mis hijos"],
               "Incapacidad": ["Incapacidad del IMSS por enfermedad general", "Infección respiratoria"]}
    candidatos = [e for e in empleados if e.get("fecha_ingreso", "9999") < (hoy - timedelta(days=400)).isoformat()]
    rng.shuffle(candidatos)
    creadas = 0
    for (tipo, estado, desfase, largo), e in zip(plan, candidatos):
        inicio = hoy + timedelta(days=desfase)
        while inicio.weekday() not in cfg.DIAS_LABORALES:
            inicio += timedelta(days=1)
        fin = inicio
        while dias_habiles(inicio, fin) < largo:
            fin += timedelta(days=1)
        formulario = {"empleado_id": str(e["_id"]), "tipo": tipo, "inicio": inicio.isoformat(),
                      "fin": fin.isoformat(), "motivo": rng.choice(motivos[tipo])}
        solicitud, errores, _ = svc_permisos.validar(db, formulario, hoy)
        if errores:
            continue
        solicitud.update(estado=estado, lote=cfg.LOTE_DEMO)
        if estado != "Pendiente":
            solicitud["resuelto"] = solicitud["creado"]
        db.permisos.insert_one(solicitud)
        creadas += 1
    return creadas


def main(argumentos):
    db = get_db()
    if "--borrar" in argumentos:
        a = db.asistencias.delete_many({"lote": cfg.LOTE_DEMO}).deleted_count
        p = db.permisos.delete_many({"lote": cfg.LOTE_DEMO}).deleted_count
        print(f"Se borraron {a:,} asistencias y {p:,} solicitudes de ejemplo.")
        return
    print("Revisando índices ...")
    indices.crear(db)
    rng = random.Random(SEMILLA)
    momento = ahora()
    hoy = momento.date()
    empleados = list(db.empleados.find({"activo": True}).sort([("nombre", 1), ("_id", 1)]).limit(EMPLEADOS))
    permisos = crear_permisos(db, empleados, hoy, rng)
    asistencias = crear_asistencias(db, empleados, hoy, momento, rng)
    print(f"Listo: {asistencias:,} asistencias y {permisos} solicitudes de ejemplo (lote «{cfg.LOTE_DEMO}»).")
    print("Para quitarlas: python datos_demo.py --borrar")


if __name__ == "__main__":
    main(sys.argv[1:])
