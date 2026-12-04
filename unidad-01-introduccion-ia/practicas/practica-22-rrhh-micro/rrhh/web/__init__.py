"""Capa web: un blueprint por sección. Las rutas leen la petición, llaman a un servicio y muestran el resultado."""
from __future__ import annotations

import csv
import io

from flask import Response, abort, current_app, redirect, request, url_for

from ..utilidades import oid


def bd():
    """Base de datos de la app (Atlas o la que se pasó a crear_app)."""
    return current_app.extensions["rrhh_db"]()


def id_o_404(valor):
    identificador = oid(valor)
    if identificador is None:
        abort(404)
    return identificador


def volver(endpoint: str, **extra):
    """Regresa a la lista con la misma página y filtros desde donde se hizo la acción."""
    conservar = {k: v for k in ("pagina", "q", "departamento", "estado") if (v := request.args.get(k))}
    return redirect(url_for(endpoint, **conservar, **extra))


def descarga_csv(filas, nombre: str) -> Response:
    """CSV en UTF-8 con BOM (Excel lo abre con acentos) enviado por partes, sin armarlo completo en memoria."""
    def generar():
        yield "﻿"
        buffer = io.StringIO()
        escritor = csv.writer(buffer)
        for i, fila in enumerate(filas):
            escritor.writerow(fila)
            if i % 500 == 0:
                yield buffer.getvalue()
                buffer.seek(0)
                buffer.truncate()
        yield buffer.getvalue()

    return Response(generar(), mimetype="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{nombre}"'})


def registrar(app) -> None:
    from . import asistencia, empleados, panel, permisos, reportes

    for modulo in (panel, empleados, asistencia, permisos, reportes):
        app.register_blueprint(modulo.bp)
