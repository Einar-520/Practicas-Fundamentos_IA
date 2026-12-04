"""Permisos, vacaciones e incapacidades: solicitar, aprobar y rechazar."""
from flask import Blueprint, abort, flash, redirect, render_template, request, url_for

from .. import config as cfg
from ..servicios import empleados as svc_empleados
from ..servicios import permisos as svc
from ..utilidades import entero, hoy, oid
from . import bd, id_o_404, volver

bp = Blueprint("permisos", __name__, url_prefix="/permisos")
ACCIONES = {"aprobar": "Aprobado", "rechazar": "Rechazado"}


def _pagina(form: dict, errores: dict, seleccionado: dict | None, codigo: int = 200):
    db = bd()
    estado = request.args.get("estado", "")
    q = request.args.get("q", "").strip()[:80]
    buscar = request.args.get("buscar", "").strip()[:80]
    saldo = svc_empleados.vacaciones(db, seleccionado, hoy()) if seleccionado else None
    return render_template("permisos.html", r=svc.listar(db, estado, q, entero(request.args.get("pagina"))),
                           conteos=svc.conteos(db), estado=estado, q=q, buscar=buscar, form=form, errores=errores,
                           candidatos=svc.opciones_empleados(db, buscar, seleccionado), seleccionado=seleccionado,
                           saldo=saldo, fecha=hoy()), codigo


@bp.get("/")
def lista():
    seleccionado = svc_empleados.obtener(bd(), oid(request.args.get("empleado")))
    return _pagina({"tipo": cfg.TIPOS_PERMISO[0]}, {}, seleccionado)


@bp.post("/")
def solicitar():
    solicitud, errores, empleado = svc.validar(bd(), request.form, hoy())
    if errores:
        return _pagina(request.form.to_dict(), errores, empleado, 422)
    svc.crear(bd(), solicitud)
    flash(f"Solicitud de {solicitud['tipo'].lower()} registrada para {solicitud['nombre']}: "
          f"{solicitud['dias']} día{'s' if solicitud['dias'] != 1 else ''} hábil{'es' if solicitud['dias'] != 1 else ''}.",
          "ok")
    return redirect(url_for("permisos.lista", estado="Pendiente"))


@bp.post("/<permiso_id>/<accion>")
def resolver(permiso_id, accion):
    estado = ACCIONES.get(accion) or abort(404)
    if svc.resolver(bd(), id_o_404(permiso_id), estado):
        flash(f"Solicitud {estado.lower()}.", "ok")
    else:
        flash("Esa solicitud ya había sido resuelta; no se cambió.", "error")
    return volver("permisos.lista")
