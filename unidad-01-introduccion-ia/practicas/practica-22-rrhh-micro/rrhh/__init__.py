"""RRHH Micro: recursos humanos para microempresas (Flask + MongoDB Atlas).

    from rrhh import crear_app
    app = crear_app()              # usa la base de Atlas del .env (se conecta al primer uso)
    app = crear_app(db=base)       # cualquier base compatible con pymongo (las pruebas usan mongomock)
"""
from __future__ import annotations

from flask import Flask, render_template

from . import config as cfg
from . import seguridad


def crear_app(db=None, configuracion: dict | None = None) -> Flask:
    from .db import ConfiguracionFaltante, cargar_env, get_db
    from .web import formato, registrar

    cargar_env()
    app = Flask(__name__)
    app.config.update(SECRET_KEY=seguridad.clave_secreta(), JSON_AS_ASCII=False,
                      MAX_CONTENT_LENGTH=64 * 1024)          # los formularios son pequeños
    app.config.update(configuracion or {})
    app.extensions["rrhh_db"] = (lambda: db) if db is not None else get_db

    seguridad.instalar(app)
    formato.instalar(app)
    registrar(app)

    try:
        from pymongo.errors import PyMongoError
    except ImportError:                     # pragma: no cover
        PyMongoError = ConfiguracionFaltante  # noqa: N806

    @app.errorhandler(ConfiguracionFaltante)
    def sin_configuracion(error):
        return render_template("error.html", codigo=503, titulo="Falta configurar MongoDB Atlas",
                               mensaje=str(error), conexion=True), 503

    @app.errorhandler(PyMongoError)
    def sin_conexion(error):
        app.logger.exception("Error de MongoDB")
        return render_template("error.html", codigo=503, titulo="No se pudo consultar MongoDB Atlas",
                               mensaje="Revisa tu conexión a internet y que tu IP esté autorizada en Atlas "
                                       "(Network Access).", conexion=True), 503

    @app.errorhandler(400)
    @app.errorhandler(404)
    @app.errorhandler(405)
    def error_http(error):
        titulos = {400: "Solicitud no válida", 404: "No encontramos esa página", 405: "Acción no permitida"}
        return render_template("error.html", codigo=error.code, titulo=titulos[error.code],
                               mensaje=error.description if error.code == 400 else
                               "El enlace no existe o el registro ya fue eliminado."), error.code

    return app


__all__ = ["crear_app", "cfg"]
