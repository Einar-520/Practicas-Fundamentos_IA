"""Asistencia del día: registrar entrada y salida."""
from flask import Blueprint, abort, flash, render_template, request

from ..servicios import asistencia as svc
from ..servicios import empleados as svc_empleados
from ..utilidades import entero, hoy
from . import bd, id_o_404, volver

bp = Blueprint("asistencia", __name__, url_prefix="/asistencia")


@bp.get("/")
def dia():
    db, fecha = bd(), hoy()
    q = request.args.get("q", "").strip()[:80]
    departamento = request.args.get("departamento", "")
    resultado = svc.del_dia(db, fecha, q, departamento, entero(request.args.get("pagina")))
    return render_template("asistencia.html", r=resultado, resumen=svc.resumen_dia(db, fecha), fecha=fecha,
                           activos=db.empleados.count_documents({"activo": True}), q=q, departamento=departamento)


def _registrar(empleado_id, funcion):
    db = bd()
    empleado = svc_empleados.obtener(db, id_o_404(empleado_id)) or abort(404)
    correcto, mensaje = funcion(db, empleado)
    flash(mensaje, "ok" if correcto else "error")
    return volver("asistencia.dia")


@bp.post("/<empleado_id>/entrada")
def entrada(empleado_id):
    return _registrar(empleado_id, svc.registrar_entrada)


@bp.post("/<empleado_id>/salida")
def salida(empleado_id):
    return _registrar(empleado_id, svc.registrar_salida)
