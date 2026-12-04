"""Panel general: indicadores del día y de la plantilla."""
from flask import Blueprint, render_template

from ..servicios import panel as svc
from ..utilidades import hoy
from . import bd

bp = Blueprint("panel", __name__)


@bp.get("/")
def inicio():
    fecha = hoy()
    return render_template("panel.html", d=svc.indicadores(bd(), fecha), fecha=fecha)
