"""Reportes: asistencia por periodo, nómina por departamento y estado de la base en Atlas."""
from flask import Blueprint, abort, render_template, request

from .. import config as cfg
from ..servicios import asistencia as svc_asistencia
from ..servicios import panel as svc_panel
from ..servicios import sistema as svc_sistema
from ..utilidades import hoy, leer_fecha
from . import bd, descarga_csv

bp = Blueprint("reportes", __name__, url_prefix="/reportes")


def _periodo():
    inicial, final = svc_asistencia.periodo_predeterminado(hoy())
    desde = leer_fecha(request.args.get("desde")) if request.args.get("desde") else inicial
    hasta = leer_fecha(request.args.get("hasta")) if request.args.get("hasta") else final
    departamento = request.args.get("departamento", "")
    return desde, hasta, departamento if departamento in cfg.DEPARTAMENTOS else ""


@bp.get("/")
def asistencia():
    desde, hasta, departamento = _periodo()
    error = svc_asistencia.rango_valido(desde, hasta)
    reporte = None if error else svc_asistencia.reporte(bd(), desde, hasta, departamento)
    return render_template("reportes/asistencia.html", reporte=reporte, error=error, departamento=departamento,
                           desde=desde or request.args.get("desde"), hasta=hasta or request.args.get("hasta"))


@bp.get("/asistencia.csv")
def asistencia_csv():
    desde, hasta, departamento = _periodo()
    if svc_asistencia.rango_valido(desde, hasta):
        abort(400, description=svc_asistencia.rango_valido(desde, hasta))
    return descarga_csv(svc_asistencia.filas_csv(bd(), desde, hasta, departamento),
                        f"asistencia_{desde.isoformat()}_{hasta.isoformat()}.csv")


@bp.get("/nomina")
def nomina():
    departamentos = svc_panel.por_departamento(bd())
    return render_template("reportes/nomina.html", departamentos=departamentos,
                           totales=svc_panel.totales(departamentos))


@bp.get("/nomina.csv")
def nomina_csv():
    departamento = request.args.get("departamento", "")
    sufijo = f"_{departamento.lower()}" if departamento in cfg.DEPARTAMENTOS else ""
    return descarga_csv(svc_panel.filas_nomina_csv(bd(), departamento), f"nomina_quincenal{sufijo}.csv")


@bp.get("/atlas")
def atlas():
    return render_template("reportes/atlas.html", s=svc_sistema.estado(bd()))
