"""Empleados: lista con filtros, alta, ficha, edición, baja y eliminación."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import config as cfg
from ..servicios import asistencia as svc_asistencia
from ..servicios import empleados as svc
from ..servicios import permisos as svc_permisos
from ..utilidades import entero, hoy
from . import bd, id_o_404, volver

bp = Blueprint("empleados", __name__, url_prefix="/empleados")


def _empleado(empleado_id) -> dict:
    return svc.obtener(bd(), id_o_404(empleado_id)) or abort(404)


@bp.get("/")
def lista():
    q = request.args.get("q", "").strip()[:80]
    departamento = request.args.get("departamento", "")
    estado = request.args.get("estado", "")
    resultado = svc.buscar(bd(), q, departamento, estado, entero(request.args.get("pagina")))
    return render_template("empleados/lista.html", r=resultado, q=q, departamento=departamento, estado=estado,
                           antiguedad=svc.antiguedad, fecha=hoy())


@bp.route("/nuevo", methods=["GET", "POST"])
def nuevo():
    if request.method == "POST":
        documento, errores = svc.validar(request.form, hoy())
        if not errores and svc.correo_en_uso(bd(), documento["correo"]):
            errores["correo"] = "Ya hay un empleado registrado con ese correo."
        if errores:
            return render_template("empleados/formulario.html", e=documento, errores=errores, nuevo=True), 422
        nuevo_id = svc.crear(bd(), documento)
        flash(f"{documento['nombre']} quedó registrado como empleado activo.", "ok")
        return redirect(url_for("empleados.ficha", empleado_id=nuevo_id))
    vacio = {"fecha_ingreso": hoy().isoformat(), "turno": cfg.TURNO_PREDETERMINADO}
    return render_template("empleados/formulario.html", e=vacio, errores={}, nuevo=True)


@bp.get("/<empleado_id>")
def ficha(empleado_id):
    db, fecha = bd(), hoy()
    e = _empleado(empleado_id)
    asistencias = list(db.asistencias.find({"empleado_id": e["_id"]}).sort("fecha", -1).limit(10))
    return render_template("empleados/ficha.html", e=e, fecha=fecha, vac=svc.vacaciones(db, e, fecha),
                           antiguedad=svc.antiguedad(e.get("fecha_ingreso"), fecha), turno=svc_asistencia.turno(e),
                           asistencias=asistencias, estado_asistencia=svc_asistencia.estado,
                           permisos=svc_permisos.de_empleado(db, e["_id"]))


@bp.route("/<empleado_id>/editar", methods=["GET", "POST"])
def editar(empleado_id):
    e = _empleado(empleado_id)
    if request.method == "POST":
        documento, errores = svc.validar(request.form, hoy())
        if not errores and svc.correo_en_uso(bd(), documento["correo"], excluir=e["_id"]):
            errores["correo"] = "Ese correo ya pertenece a otro empleado."
        if errores:
            return render_template("empleados/formulario.html", e={**documento, "_id": e["_id"]}, errores=errores,
                                   nuevo=False), 422
        svc.actualizar(bd(), e["_id"], documento)
        flash("Los datos se actualizaron.", "ok")
        return redirect(url_for("empleados.ficha", empleado_id=e["_id"]))
    return render_template("empleados/formulario.html", e=e, errores={}, nuevo=False)


@bp.post("/<empleado_id>/estado")
def estado(empleado_id):
    e = _empleado(empleado_id)
    activo = svc.cambiar_estado(bd(), e)
    flash(f"{e['nombre']} {'se reactivó' if activo else 'quedó dado de baja'}.", "ok")
    if request.args.get("desde") == "ficha":
        return redirect(url_for("empleados.ficha", empleado_id=e["_id"]))
    return volver("empleados.lista")


@bp.post("/<empleado_id>/eliminar")
def eliminar(empleado_id):
    e = _empleado(empleado_id)
    borrados = svc.eliminar(bd(), e["_id"])
    flash(f"Se eliminó a {e['nombre']} junto con {borrados['asistencias']} registros de asistencia y "
          f"{borrados['permisos']} solicitudes.", "ok")
    return redirect(url_for("empleados.lista"))
