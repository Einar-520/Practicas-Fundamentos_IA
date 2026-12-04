"""Permisos, vacaciones e incapacidades: validación de solicitudes y su aprobación."""
from __future__ import annotations

from datetime import date, timedelta

from .. import config as cfg
from ..utilidades import Pagina, ahora, dias_habiles, filtro_texto, leer_fecha, oid, paginar
from . import empleados as svc_empleados

ORDEN = [("inicio", -1), ("_id", -1)]          # índices inicio y estado_inicio


def validar(db, form, hoy: date) -> tuple[dict, dict, dict | None]:
    """Devuelve (solicitud, errores, empleado). Revisa fechas, traslapes y saldo de vacaciones."""
    errores = {}
    empleado = svc_empleados.obtener(db, oid(form.get("empleado_id")))
    if not empleado:
        errores["empleado_id"] = "Elige un empleado de la lista."
    elif not empleado.get("activo", True):
        errores["empleado_id"] = f"{empleado['nombre']} está dado de baja."

    tipo = str(form.get("tipo", ""))
    if tipo not in cfg.TIPOS_PERMISO:
        errores["tipo"] = "Elige el tipo de solicitud."

    inicio, fin = leer_fecha(form.get("inicio")), leer_fecha(form.get("fin"))
    dias = 0
    if not inicio or not fin:
        errores["fechas"] = "Indica la fecha de inicio y la de fin."
    elif fin < inicio:
        errores["fechas"] = "La fecha de fin es anterior a la de inicio."
    elif (fin - inicio).days + 1 > cfg.MAX_DIAS_PERMISO:
        errores["fechas"] = f"Una solicitud puede abarcar hasta {cfg.MAX_DIAS_PERMISO} días naturales."
    elif inicio < hoy - timedelta(days=cfg.DIAS_RETROACTIVOS):
        errores["fechas"] = f"Solo se pueden registrar ausencias de los últimos {cfg.DIAS_RETROACTIVOS} días."
    else:
        dias = dias_habiles(inicio, fin)
        if not dias:
            errores["fechas"] = "El periodo no incluye días laborales."

    motivo = " ".join(str(form.get("motivo", "")).split())
    if len(motivo) > cfg.LARGO_MOTIVO:
        errores["motivo"] = f"El motivo admite hasta {cfg.LARGO_MOTIVO} caracteres."

    if empleado and not errores:
        traslape = db.permisos.find_one({"empleado_id": empleado["_id"], "estado": {"$in": ["Pendiente", "Aprobado"]},
                                         "inicio": {"$lte": fin.isoformat()}, "fin": {"$gte": inicio.isoformat()}})
        if traslape:
            errores["fechas"] = (f"Se cruza con {traslape['tipo'].lower()} del {traslape['inicio']} al "
                                 f"{traslape['fin']} ({traslape['estado'].lower()}).")
        elif tipo == "Vacaciones":
            saldo = svc_empleados.vacaciones(db, empleado, hoy)
            if not saldo["dias_ley"]:
                errores["tipo"] = (f"{empleado['nombre']} tendrá derecho a vacaciones al cumplir un año, el "
                                   f"{saldo['primer_aniversario'].isoformat()}.")
            elif dias > saldo["disponibles"]:
                errores["fechas"] = (f"Pide {dias} días hábiles y solo tiene {saldo['disponibles']} disponibles "
                                     "en su periodo vigente.")

    solicitud = {"empleado_id": empleado["_id"] if empleado else None,
                 "nombre": empleado["nombre"] if empleado else "",
                 "departamento": empleado.get("departamento", "") if empleado else "",
                 "tipo": tipo, "inicio": inicio.isoformat() if inicio else "", "fin": fin.isoformat() if fin else "",
                 "dias": dias, "motivo": motivo, "estado": "Pendiente",
                 "creado": ahora().isoformat(timespec="seconds")}
    return solicitud, errores, empleado


def crear(db, solicitud: dict):
    return db.permisos.insert_one(dict(solicitud)).inserted_id


def resolver(db, permiso_id, estado: str) -> bool:
    """Aprueba o rechaza. Solo cambia solicitudes pendientes: una ya resuelta no se puede voltear."""
    if estado not in ("Aprobado", "Rechazado") or permiso_id is None:
        return False
    cambio = db.permisos.update_one({"_id": permiso_id, "estado": "Pendiente"},
                                    {"$set": {"estado": estado, "resuelto": ahora().isoformat(timespec="seconds")}})
    return cambio.modified_count == 1


def listar(db, estado: str = "", q: str = "", pagina: int = 1) -> Pagina:
    filtro = {}
    if estado in cfg.ESTADOS_PERMISO:
        filtro["estado"] = estado
    if q:
        filtro.update(filtro_texto(q, ["nombre", "motivo"]))
    resultado = paginar(db.permisos, filtro, ORDEN, pagina)
    completar_nombres(db, resultado.elementos)
    return resultado


def completar_nombres(db, solicitudes: list[dict]) -> None:
    """Las solicitudes de la versión anterior no guardaban el nombre: se busca solo el de esta página."""
    faltan = list({s["empleado_id"] for s in solicitudes if not s.get("nombre")})
    if faltan:
        nombres = {e["_id"]: e for e in db.empleados.find({"_id": {"$in": faltan}}, {"nombre": 1, "departamento": 1})}
        for s in solicitudes:
            if not s.get("nombre"):
                e = nombres.get(s["empleado_id"], {})
                s["nombre"], s["departamento"] = e.get("nombre", "(eliminado)"), e.get("departamento", "")
    for s in solicitudes:
        if not s.get("dias") and leer_fecha(s.get("inicio")) and leer_fecha(s.get("fin")):
            s["dias"] = dias_habiles(leer_fecha(s["inicio"]), leer_fecha(s["fin"]))


def conteos(db) -> dict:
    salida = {e: 0 for e in cfg.ESTADOS_PERMISO}
    for fila in db.permisos.aggregate([{"$group": {"_id": "$estado", "n": {"$sum": 1}}}]):
        if fila["_id"] in salida:
            salida[fila["_id"]] = fila["n"]
    salida["Todas"] = sum(salida.values())
    return salida


def de_empleado(db, empleado_id, limite: int = 8) -> list[dict]:
    return list(db.permisos.find({"empleado_id": empleado_id}).sort(ORDEN).limit(limite))


def pendientes(db, limite: int = 5) -> list[dict]:
    """Las más antiguas primero: son las que llevan más tiempo esperando respuesta."""
    lista = list(db.permisos.find({"estado": "Pendiente"}).sort([("inicio", 1), ("_id", 1)]).limit(limite))
    completar_nombres(db, lista)
    return lista


def ausentes(db, fecha: date) -> list[dict]:
    """Solicitudes aprobadas que cubren la fecha (personas que no deben checar ese día)."""
    dia = fecha.isoformat()
    lista = list(db.permisos.find({"estado": "Aprobado", "inicio": {"$lte": dia}, "fin": {"$gte": dia}}).limit(50))
    completar_nombres(db, lista)
    return lista


def opciones_empleados(db, buscar: str = "", seleccionado=None) -> list[dict]:
    """Empleados activos para la lista desplegable (pocos: con 100,000 se filtra escribiendo)."""
    filtro = {"activo": True}
    if buscar:
        filtro.update(filtro_texto(buscar, ["nombre"]))
    lista = list(db.empleados.find(filtro, {"nombre": 1, "departamento": 1})
                 .sort(svc_empleados.ORDEN).limit(cfg.OPCIONES_EMPLEADOS))
    if seleccionado and all(e["_id"] != seleccionado["_id"] for e in lista):
        lista.insert(0, seleccionado)
    return lista
