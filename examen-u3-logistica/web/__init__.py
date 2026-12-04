"""Capa de presentación: aplicación Flask del Sistema Inteligente de Distribución."""
from __future__ import annotations

import os
import secrets
from datetime import datetime
from pathlib import Path

from flask import Flask, render_template, request, session

from logistica import configuracion as cfg
from logistica.configuracion import RUTAS, Rutas
from logistica.pipeline import GestorTareas

CSP = ("default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self'; "
       "connect-src 'self'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def crear_app(rutas: Rutas = RUTAS, gestor: GestorTareas | None = None, pruebas: bool = False,
              coleccion_usuarios=None) -> Flask:
    """`coleccion_usuarios`: función que devuelve la colección de MongoDB (None = Atlas)."""
    raiz = Path(__file__).resolve().parent
    app = Flask(__name__, template_folder=str(raiz / "templates"), static_folder=str(raiz / "static"))
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_NAME="logimex_sesion",
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Strict",
        MAX_CONTENT_LENGTH=4 * 1024 * 1024,
        TESTING=pruebas,
        RUTAS=rutas,
    )
    app.extensions["usuarios"] = coleccion_usuarios
    app.extensions["gestor"] = gestor or GestorTareas(rutas, coleccion_usuarios)

    @app.after_request
    def proteger(respuesta):
        respuesta.headers["Content-Security-Policy"] = CSP
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Referrer-Policy"] = "same-origin"
        if respuesta.mimetype in ("text/html", "application/json"):
            respuesta.headers["Cache-Control"] = "no-store"
        return respuesta

    @app.context_processor
    def contexto():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)

        def imagen(nombre: str):
            ruta = rutas.resultados / nombre
            if not ruta.exists():
                return None
            return f"/resultados/{nombre}?v={int(ruta.stat().st_mtime)}"

        return {"cfg": cfg, "csrf_token": session["csrf"], "imagen": imagen,
                "endpoint": request.endpoint or "", "anio": datetime.now().year}

    @app.template_filter("entero")
    def entero(valor):
        try:
            return f"{int(round(float(valor))):,}"
        except (TypeError, ValueError):
            return "—"

    @app.template_filter("decimal")
    def decimal(valor, cifras=2):
        try:
            return f"{float(valor):,.{cifras}f}"
        except (TypeError, ValueError):
            return "—"

    @app.template_filter("porcentaje")
    def porcentaje(valor, cifras=2):
        try:
            return f"{float(valor) * 100:.{cifras}f} %"
        except (TypeError, ValueError):
            return "—"

    @app.template_filter("dia")
    def dia(valor):
        try:
            momento = datetime.fromisoformat(str(valor))
        except ValueError:
            return "—"
        return f"{momento.day} {MESES[momento.month - 1]} {momento.year}"

    @app.template_filter("telefono")
    def telefono(valor):
        """5512345678 -> 55 1234 5678 · 9994137575 -> 999 413 7575 (lada de 2 o 3 dígitos)."""
        numero = str(valor or "")
        if len(numero) != 10 or not numero.isdigit():
            return numero or "—"
        lada = 2 if numero[:2] in ("55", "33", "81") else 3
        return f"{numero[:lada]} {numero[lada:lada + 4 - (lada == 3)]} {numero[lada + 4 - (lada == 3):]}"

    @app.template_filter("fecha")
    def fecha(valor):
        try:
            momento = datetime.fromisoformat(str(valor))
        except ValueError:
            return "—"
        return f"{momento.day} {MESES[momento.month - 1]} {momento.year}, {momento:%H:%M}"

    from .rutas import bp
    app.register_blueprint(bp)

    @app.errorhandler(404)
    def no_encontrado(_error):
        return render_template("error.html", codigo=404, mensaje="La página que buscas no existe."), 404

    @app.errorhandler(413)
    def muy_grande(_error):
        return {"ok": False, "mensaje": "La solicitud es demasiado grande."}, 413

    return app
