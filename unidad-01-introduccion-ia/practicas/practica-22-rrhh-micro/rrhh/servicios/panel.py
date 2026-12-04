"""Indicadores del panel y resumen de nómina, calculados en MongoDB con aggregate."""
from __future__ import annotations

from datetime import date

from .. import config as cfg
from ..utilidades import sumar_anios
from . import asistencia as svc_asistencia
from . import permisos as svc_permisos

TRAMOS = ["Menos de 1 año", "1 a 3 años", "3 a 5 años", "5 a 10 años", "Más de 10 años"]


def por_departamento(db) -> list[dict]:
    """Plantilla y nómina por departamento en un solo recorrido de la colección."""
    filas = list(db.empleados.aggregate([
        {"$group": {
            "_id": "$departamento",
            "total": {"$sum": 1},
            "activos": {"$sum": {"$cond": ["$activo", 1, 0]}},
            "nomina": {"$sum": {"$cond": ["$activo", "$salario_mensual", 0]}},
            "minimo": {"$min": "$salario_mensual"},
            "maximo": {"$max": "$salario_mensual"},
        }},
        {"$sort": {"activos": -1}},
    ]))
    for f in filas:
        f["departamento"] = f.pop("_id") or "Sin departamento"
        f["bajas"] = f["total"] - f["activos"]
        f["quincenal"] = f["nomina"] / 2
        f["promedio"] = f["nomina"] / f["activos"] if f["activos"] else 0
    return filas


def antiguedad(db, hoy: date) -> list[dict]:
    """Empleados activos por tramo de antigüedad. Las fechas ISO se comparan como texto."""
    limites = [sumar_anios(hoy, -n).isoformat() for n in (1, 3, 5, 10)]
    rama = lambda limite, etiqueta: {"case": {"$gt": ["$fecha_ingreso", limite]}, "then": etiqueta}  # noqa: E731
    conteo = {f["_id"]: f["n"] for f in db.empleados.aggregate([
        {"$match": {"activo": True}},
        {"$group": {"_id": {"$switch": {"branches": [rama(l, t) for l, t in zip(limites, TRAMOS)],
                                        "default": TRAMOS[-1]}}, "n": {"$sum": 1}}},
    ])}
    return [{"tramo": t, "n": conteo.get(t, 0)} for t in TRAMOS]


def totales(departamentos: list[dict]) -> dict:
    activos = sum(d["activos"] for d in departamentos)
    nomina = sum(d["nomina"] for d in departamentos)
    return {"total": sum(d["total"] for d in departamentos), "activos": activos,
            "bajas": sum(d["bajas"] for d in departamentos), "nomina": nomina, "quincenal": nomina / 2,
            "promedio": nomina / activos if activos else 0,
            "minimo": min((d["minimo"] for d in departamentos if d["minimo"] is not None), default=0),
            "maximo": max((d["maximo"] for d in departamentos if d["maximo"] is not None), default=0)}


def indicadores(db, hoy: date) -> dict:
    departamentos = por_departamento(db)
    resumen = totales(departamentos)
    dia = svc_asistencia.resumen_dia(db, hoy)
    ausentes = svc_permisos.ausentes(db, hoy)
    esperados = max(0, resumen["activos"] - len(ausentes))
    maximo = max((d["activos"] for d in departamentos), default=0)
    for d in departamentos:
        d["pct"] = round(100 * d["activos"] / maximo, 1) if maximo else 0
    tramos = antiguedad(db, hoy)
    mayor = max((t["n"] for t in tramos), default=0)
    for t in tramos:
        t["pct"] = round(100 * t["n"] / mayor, 1) if mayor else 0
    return {"resumen": resumen, "departamentos": departamentos, "tramos": tramos, "dia": dia,
            "ausentes": ausentes, "esperados": esperados, "laborable": hoy.weekday() in cfg.DIAS_LABORALES,
            "conteos": svc_permisos.conteos(db), "pendientes": svc_permisos.pendientes(db)}


def filas_nomina_csv(db, departamento: str = ""):
    """Nómina quincenal estimada de cada empleado activo (salario mensual / 2)."""
    filtro = {"activo": True}
    if departamento in cfg.DEPARTAMENTOS:
        filtro["departamento"] = departamento
    yield ["empleado", "departamento", "puesto", "turno", "fecha_ingreso", "salario_mensual", "salario_diario",
           "quincena"]
    proyeccion = {"nombre": 1, "departamento": 1, "puesto": 1, "turno": 1, "fecha_ingreso": 1, "salario_mensual": 1}
    for e in db.empleados.find(filtro, proyeccion).sort([("departamento", 1), ("nombre", 1), ("_id", 1)]).batch_size(2000):
        mensual = float(e.get("salario_mensual") or 0)
        yield [e.get("nombre", ""), e.get("departamento", ""), e.get("puesto", ""),
               e.get("turno", cfg.TURNO_PREDETERMINADO), e.get("fecha_ingreso", ""), f"{mensual:.2f}",
               f"{mensual / 30:.2f}", f"{mensual / 2:.2f}"]
