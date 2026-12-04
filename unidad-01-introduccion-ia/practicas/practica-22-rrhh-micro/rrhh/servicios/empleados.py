"""Empleados: validación del formulario, consultas, antigüedad y vacaciones según la LFT."""
from __future__ import annotations

import re
from datetime import date, timedelta

from .. import config as cfg
from ..utilidades import (Pagina, ahora, anios_cumplidos, dias_habiles, filtro_texto, leer_fecha, paginar,
                          sumar_anios)

ORDEN = [("nombre", 1), ("_id", 1)]            # coincide con los índices nombre_id y *_nombre_id
CAMPOS_BUSQUEDA = ["nombre", "puesto", "correo"]
PATRON_NOMBRE = re.compile(r"[^\W\d_]+(?:[ '.-]+[^\W\d_]+)*\.?")
PATRON_CORREO = re.compile(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}")
PATRON_RFC = re.compile(r"[A-ZÑ&]{4}\d{6}[A-Z\d]{3}")     # RFC de persona física (13 caracteres)
ESTADOS = {"activos": True, "bajas": False}


# ---------------------------------------------------------------------------
# Validación
# ---------------------------------------------------------------------------
def validar(form, hoy: date) -> tuple[dict, dict]:
    """Convierte el formulario en un documento y junta los errores por campo.

    Devuelve (documento, errores); si errores está vacío, el documento se puede guardar.
    El documento conserva lo escrito para volver a mostrar el formulario con los errores."""
    texto = lambda nombre: " ".join(str(form.get(nombre, "")).split())  # noqa: E731
    errores = {}

    nombre = texto("nombre")
    if not nombre:
        errores["nombre"] = "Escribe el nombre completo."
    elif not 5 <= len(nombre) <= 80 or not PATRON_NOMBRE.fullmatch(nombre):
        errores["nombre"] = "Usa solo letras y espacios (de 5 a 80 caracteres)."

    puesto = texto("puesto")
    if not 2 <= len(puesto) <= 60:
        errores["puesto"] = "Escribe el puesto (de 2 a 60 caracteres)."

    departamento = texto("departamento")
    if departamento not in cfg.DEPARTAMENTOS:
        errores["departamento"] = "Elige un departamento de la lista."

    correo = texto("correo").lower()
    if correo and (len(correo) > 100 or not PATRON_CORREO.fullmatch(correo)):
        errores["correo"] = "El correo no tiene un formato válido (ejemplo: ana@empresa.mx)."

    telefono = re.sub(r"[\s()-]", "", texto("telefono"))
    if telefono and not re.fullmatch(r"\d{10}", telefono):
        errores["telefono"] = "El teléfono debe tener 10 dígitos."

    rfc = texto("rfc").upper().replace(" ", "")
    if rfc and not PATRON_RFC.fullmatch(rfc):
        errores["rfc"] = "El RFC de persona física tiene 13 caracteres: 4 letras, 6 dígitos y 3 de homoclave."

    nss = re.sub(r"\D", "", texto("nss"))
    if texto("nss") and len(nss) != 11:
        errores["nss"] = "El NSS del IMSS tiene 11 dígitos."

    turno = texto("turno") or cfg.TURNO_PREDETERMINADO
    if turno not in cfg.TURNOS:
        errores["turno"] = "Elige un turno de la lista."

    try:
        salario = round(float(texto("salario").replace(",", "").replace("$", "")), 2)
        if not 0 < salario <= cfg.SALARIO_MAXIMO:
            raise ValueError
    except ValueError:
        salario = texto("salario")
        errores["salario"] = f"Escribe un salario mensual mayor que 0 y hasta {cfg.SALARIO_MAXIMO:,}."

    ingreso = leer_fecha(form.get("fecha_ingreso"))
    if not ingreso:
        errores["fecha_ingreso"] = "Indica la fecha de ingreso."
    elif ingreso > hoy:
        errores["fecha_ingreso"] = "La fecha de ingreso no puede ser futura."
    elif ingreso.year < 1950:
        errores["fecha_ingreso"] = "Revisa el año de ingreso."

    documento = {"nombre": nombre, "puesto": puesto, "departamento": departamento, "correo": correo,
                 "telefono": telefono, "rfc": rfc, "nss": nss, "turno": turno, "salario_mensual": salario,
                 "fecha_ingreso": ingreso.isoformat() if ingreso else str(form.get("fecha_ingreso") or "")}
    return documento, errores


def correo_en_uso(db, correo: str, excluir=None) -> bool:
    if not correo:
        return False
    filtro = {"correo": correo}
    if excluir is not None:
        filtro["_id"] = {"$ne": excluir}
    return db.empleados.find_one(filtro, {"_id": 1}) is not None


# ---------------------------------------------------------------------------
# Consultas y cambios
# ---------------------------------------------------------------------------
def normalizar(empleado: dict) -> dict:
    """Los 100,000 empleados de la carga masiva no tienen turno, RFC ni NSS: se completan aquí."""
    empleado.setdefault("turno", cfg.TURNO_PREDETERMINADO)
    empleado.setdefault("rfc", "")
    empleado.setdefault("nss", "")
    empleado.setdefault("activo", True)
    return empleado


def buscar(db, q: str = "", departamento: str = "", estado: str = "", pagina: int = 1) -> Pagina:
    filtro = {}
    if estado in ESTADOS:
        filtro["activo"] = ESTADOS[estado]
    if departamento in cfg.DEPARTAMENTOS:
        filtro["departamento"] = departamento
    if q:
        filtro.update(filtro_texto(q, CAMPOS_BUSQUEDA))
    resultado = paginar(db.empleados, filtro, ORDEN, pagina)
    resultado.elementos = [normalizar(e) for e in resultado.elementos]
    return resultado


def obtener(db, empleado_id) -> dict | None:
    if empleado_id is None:
        return None
    empleado = db.empleados.find_one({"_id": empleado_id})
    return normalizar(empleado) if empleado else None


def crear(db, documento: dict):
    documento = {**documento, "activo": True, "creado": ahora().isoformat(timespec="seconds")}
    return db.empleados.insert_one(documento).inserted_id


def actualizar(db, empleado_id, documento: dict) -> bool:
    cambios = {**documento, "actualizado": ahora().isoformat(timespec="seconds")}
    return db.empleados.update_one({"_id": empleado_id}, {"$set": cambios}).matched_count == 1


def cambiar_estado(db, empleado: dict) -> bool:
    """Alterna activo/baja. El filtro con el estado actual evita pisar un cambio simultáneo."""
    nuevo = not empleado.get("activo", True)
    db.empleados.update_one({"_id": empleado["_id"], "activo": empleado.get("activo", True)},
                            {"$set": {"activo": nuevo, "actualizado": ahora().isoformat(timespec="seconds")}})
    return nuevo


def eliminar(db, empleado_id) -> dict:
    """Borra al empleado con su asistencia y sus permisos (no quedan registros huérfanos)."""
    return {"empleados": db.empleados.delete_one({"_id": empleado_id}).deleted_count,
            "asistencias": db.asistencias.delete_many({"empleado_id": empleado_id}).deleted_count,
            "permisos": db.permisos.delete_many({"empleado_id": empleado_id}).deleted_count}


# ---------------------------------------------------------------------------
# Antigüedad y vacaciones (Ley Federal del Trabajo, reforma de 2023)
# ---------------------------------------------------------------------------
def dias_por_ley(anios: int) -> int:
    """Art. 76 LFT: 12 días al cumplir el primer año y 2 más por año hasta 20 (5 años);
    a partir del sexto año, 2 días más por cada 5 años de servicio."""
    if anios < 1:
        return 0
    if anios <= 5:
        return 10 + 2 * anios
    return 22 + 2 * ((anios - 6) // 5)


def antiguedad(fecha_ingreso, hoy: date) -> str:
    ingreso = leer_fecha(fecha_ingreso)
    if not ingreso:
        return "—"
    anios = anios_cumplidos(ingreso, hoy)
    meses = (hoy.year - ingreso.year) * 12 + hoy.month - ingreso.month - (hoy.day < ingreso.day) - anios * 12
    partes = ([f"{anios} año{'s' if anios != 1 else ''}"] if anios else []) + \
             ([f"{meses} mes{'es' if meses != 1 else ''}"] if meses or not anios else [])
    return " ".join(partes)


def vacaciones(db, empleado: dict, hoy: date) -> dict:
    """Saldo del periodo vigente: días que da la ley menos los aprobados y los pendientes."""
    ingreso = leer_fecha(empleado.get("fecha_ingreso")) or hoy
    anios = anios_cumplidos(ingreso, hoy)
    salario_diario = float(empleado.get("salario_mensual") or 0) / 30
    datos = {"anios": anios, "dias_ley": dias_por_ley(anios), "tomados": 0, "pendientes": 0,
             "primer_aniversario": sumar_anios(ingreso, 1), "periodo_inicio": None, "periodo_fin": None}
    if anios >= 1:
        inicio = sumar_anios(ingreso, anios)
        datos["periodo_inicio"], datos["periodo_fin"] = inicio, sumar_anios(ingreso, anios + 1) - timedelta(days=1)
        for s in db.permisos.find({"empleado_id": empleado["_id"], "tipo": "Vacaciones",
                                   "estado": {"$in": ["Aprobado", "Pendiente"]}, "inicio": {"$gte": inicio.isoformat()}},
                                  {"dias": 1, "estado": 1, "inicio": 1, "fin": 1}):
            dias = s.get("dias") or dias_habiles(leer_fecha(s["inicio"]), leer_fecha(s["fin"]))
            datos["tomados" if s["estado"] == "Aprobado" else "pendientes"] += dias
    datos["disponibles"] = max(0, datos["dias_ley"] - datos["tomados"] - datos["pendientes"])
    datos["usados_pct"] = round(100 * (datos["tomados"] + datos["pendientes"]) / datos["dias_ley"]) if datos["dias_ley"] else 0
    # Art. 80 LFT: prima vacacional de al menos 25 % del salario de los días de vacaciones
    datos["prima"] = round(salario_diario * datos["dias_ley"] * 0.25, 2)
    return datos
