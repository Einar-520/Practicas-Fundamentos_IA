"""Asistencia: entrada y salida, retardos según el turno, resumen del día y reporte por periodo."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta

from .. import config as cfg
from ..utilidades import Pagina, ahora, filtro_texto, minutos, paginar
from .empleados import ORDEN, normalizar


def turno(empleado: dict) -> tuple[str, time, time]:
    nombre = empleado.get("turno") if empleado.get("turno") in cfg.TURNOS else cfg.TURNO_PREDETERMINADO
    return (nombre, *cfg.TURNOS[nombre])


def minutos_retardo(entrada: str, hora_turno: time) -> int:
    """Minutos tarde respecto al inicio del turno; dentro de la tolerancia cuenta como puntual."""
    diferencia = minutos(entrada) - (hora_turno.hour * 60 + hora_turno.minute)
    return diferencia if diferencia > cfg.TOLERANCIA_MIN else 0


def documento_entrada(empleado: dict, momento: datetime, lote: str | None = None) -> dict:
    nombre_turno, inicio, _ = turno(empleado)
    hora = momento.strftime("%H:%M")
    doc = {"empleado_id": empleado["_id"], "fecha": momento.date().isoformat(), "entrada": hora, "salida": None,
           "turno": nombre_turno, "retardo_min": minutos_retardo(hora, inicio), "minutos_trabajados": None,
           # Copia del nombre y del departamento: el reporte y el CSV no tienen que consultar empleados
           "nombre": empleado["nombre"], "departamento": empleado.get("departamento", "")}
    if lote:
        doc["lote"] = lote
    return doc


def registrar_entrada(db, empleado: dict, momento: datetime | None = None) -> tuple[bool, str]:
    from pymongo.errors import DuplicateKeyError

    if not empleado.get("activo", True):
        return False, f"{empleado['nombre']} está dado de baja."
    doc = documento_entrada(empleado, momento or ahora())
    try:
        db.asistencias.insert_one(doc)
    except DuplicateKeyError:   # el índice único (empleado_id, fecha) impide un segundo registro
        return False, f"{empleado['nombre']} ya registró su entrada hoy."
    mensaje = f"Entrada de {empleado['nombre']} a las {doc['entrada']}"
    if doc["retardo_min"]:
        mensaje += f", con {doc['retardo_min']} min de retardo"
    return True, mensaje + "."


def registrar_salida(db, empleado: dict, momento: datetime | None = None) -> tuple[bool, str]:
    momento = momento or ahora()
    registro = db.asistencias.find_one({"empleado_id": empleado["_id"], "fecha": momento.date().isoformat()})
    if not registro:
        return False, f"{empleado['nombre']} no tiene entrada registrada hoy."
    if registro.get("salida"):
        return False, f"{empleado['nombre']} ya registró su salida a las {registro['salida']}."
    hora = momento.strftime("%H:%M")
    trabajados = max(0, minutos(hora) - minutos(registro["entrada"]))
    cambio = db.asistencias.update_one({"_id": registro["_id"], "salida": None},
                                       {"$set": {"salida": hora, "minutos_trabajados": trabajados}})
    if not cambio.modified_count:
        return False, "La salida ya se había registrado."
    return True, f"Salida de {empleado['nombre']} a las {hora} ({trabajados // 60} h {trabajados % 60:02d} min)."


def estado(registro: dict | None) -> tuple[str, str]:
    """(texto, clase) de la insignia de la tabla del día."""
    if not registro:
        return "Sin registro", "neutra"
    if registro.get("salida"):
        if registro.get("retardo_min"):
            return f"Completa · {registro['retardo_min']} min tarde", "aviso"
        return "Jornada completa", "ok"
    if registro.get("retardo_min"):
        return f"Retardo · {registro['retardo_min']} min", "aviso"
    return "En turno", "info"


def del_dia(db, fecha: date, q: str = "", departamento: str = "", pagina: int = 1) -> Pagina:
    """Empleados activos de la página pedida junto con su registro de ese día."""
    filtro = {"activo": True}
    if departamento in cfg.DEPARTAMENTOS:
        filtro["departamento"] = departamento
    if q:
        filtro.update(filtro_texto(q, ["nombre", "puesto"]))
    resultado = paginar(db.empleados, filtro, ORDEN, pagina)
    ids = [e["_id"] for e in resultado.elementos]
    registros = {a["empleado_id"]: a for a in db.asistencias.find({"fecha": fecha.isoformat(), "empleado_id": {"$in": ids}})}
    resultado.elementos = [{"e": normalizar(e), "a": registros.get(e["_id"]), "turno": turno(e),
                            "estado": estado(registros.get(e["_id"]))} for e in resultado.elementos]
    return resultado


def resumen_dia(db, fecha: date) -> dict:
    datos = next(db.asistencias.aggregate([
        {"$match": {"fecha": fecha.isoformat()}},
        {"$group": {"_id": None, "registros": {"$sum": 1},
                    "retardos": {"$sum": {"$cond": [{"$gt": ["$retardo_min", 0]}, 1, 0]}},
                    "completas": {"$sum": {"$cond": [{"$ifNull": ["$salida", False]}, 1, 0]}}}},
    ]), None) or {"registros": 0, "retardos": 0, "completas": 0}
    datos.pop("_id", None)
    datos["en_turno"] = datos["registros"] - datos["completas"]
    datos["puntuales"] = datos["registros"] - datos["retardos"]
    return datos


def reporte(db, desde: date, hasta: date, departamento: str = "") -> dict:
    """Totales por día y empleados con más retardos en el periodo."""
    filtro = {"fecha": {"$gte": desde.isoformat(), "$lte": hasta.isoformat()}}
    if departamento in cfg.DEPARTAMENTOS:
        filtro["departamento"] = departamento
    dias = list(db.asistencias.aggregate([
        {"$match": filtro},
        {"$group": {"_id": "$fecha", "registros": {"$sum": 1},
                    "retardos": {"$sum": {"$cond": [{"$gt": ["$retardo_min", 0]}, 1, 0]}},
                    "minutos_retardo": {"$sum": "$retardo_min"},
                    "minutos_trabajados": {"$sum": {"$ifNull": ["$minutos_trabajados", 0]}},
                    "completas": {"$sum": {"$cond": [{"$ifNull": ["$salida", False]}, 1, 0]}}}},
        {"$sort": {"_id": 1}},
    ]))
    for d in dias:
        d["fecha"] = date.fromisoformat(d.pop("_id"))
        d["promedio_trabajado"] = d["minutos_trabajados"] / d["completas"] if d["completas"] else None
        d["puntualidad"] = 100 * (d["registros"] - d["retardos"]) / d["registros"] if d["registros"] else 0
    registros = sum(d["registros"] for d in dias)
    retardos = sum(d["retardos"] for d in dias)
    completas = sum(d["completas"] for d in dias)
    frecuentes = list(db.asistencias.aggregate([
        {"$match": {**filtro, "retardo_min": {"$gt": 0}}},
        {"$group": {"_id": "$empleado_id", "nombre": {"$first": "$nombre"}, "departamento": {"$first": "$departamento"},
                    "veces": {"$sum": 1}, "minutos": {"$sum": "$retardo_min"}}},
        {"$sort": {"veces": -1, "minutos": -1}},
        {"$limit": 5},
    ]))
    return {"dias": dias, "registros": registros, "retardos": retardos, "completas": completas,
            "puntualidad": 100 * (registros - retardos) / registros if registros else 0,
            "promedio_trabajado": sum(d["minutos_trabajados"] for d in dias) / completas if completas else None,
            "frecuentes": frecuentes}


def filas_csv(db, desde: date, hasta: date, departamento: str = ""):
    """Registros del periodo listos para el CSV (se leen por lotes, sin cargar todo en memoria)."""
    filtro = {"fecha": {"$gte": desde.isoformat(), "$lte": hasta.isoformat()}}
    if departamento in cfg.DEPARTAMENTOS:
        filtro["departamento"] = departamento
    yield ["fecha", "empleado", "departamento", "turno", "entrada", "salida", "retardo_min", "minutos_trabajados"]
    for a in db.asistencias.find(filtro).sort([("fecha", 1), ("nombre", 1)]).batch_size(1000):
        yield [a["fecha"], a.get("nombre", ""), a.get("departamento", ""), a.get("turno", ""), a.get("entrada", ""),
               a.get("salida") or "", a.get("retardo_min", 0), a.get("minutos_trabajados") or ""]


def rango_valido(desde: date | None, hasta: date | None) -> str | None:
    if not desde or not hasta:
        return "Indica las dos fechas del periodo."
    if hasta < desde:
        return "La fecha final es anterior a la inicial."
    if (hasta - desde).days + 1 > cfg.MAX_DIAS_REPORTE:
        return f"El periodo puede abarcar hasta {cfg.MAX_DIAS_REPORTE} días."
    return None


def periodo_predeterminado(hoy: date) -> tuple[date, date]:
    """Las dos últimas semanas, hasta hoy."""
    return hoy - timedelta(days=13), hoy
