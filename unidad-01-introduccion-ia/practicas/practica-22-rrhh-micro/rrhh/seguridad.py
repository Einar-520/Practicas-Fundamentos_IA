"""Clave de sesión, protección CSRF y encabezados de seguridad."""
from __future__ import annotations

import hmac
import logging
import os
import secrets

from flask import abort, request, session

CLAVES_INSEGURAS = {"", "cambia-esta-clave", "dev", "secret"}
POLITICA = ("default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
            "form-action 'self'; frame-ancestors 'none'; base-uri 'none'; object-src 'none'")
registro = logging.getLogger("rrhh")


def clave_secreta() -> str:
    """SECRET_KEY del .env; si falta o es la de ejemplo, una aleatoria (las sesiones duran lo que el proceso)."""
    clave = os.getenv("SECRET_KEY", "")
    if clave in CLAVES_INSEGURAS:
        registro.warning("SECRET_KEY no definida o de ejemplo: se usa una clave aleatoria para esta ejecución.")
        return secrets.token_hex(32)
    return clave


def token_csrf() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    return session["csrf"]


def instalar(app) -> None:
    app.config.setdefault("SESSION_COOKIE_HTTPONLY", True)
    app.config.setdefault("SESSION_COOKIE_SAMESITE", "Lax")
    app.jinja_env.globals["csrf_token"] = token_csrf

    @app.before_request
    def verificar_csrf():
        """Todo POST debe traer el token de la sesión: otro sitio no puede enviar formularios por el usuario."""
        if request.method == "POST" and not app.config.get("CSRF_DESACTIVADO"):
            enviado = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
            esperado = session.get("csrf", "")
            if not esperado or not hmac.compare_digest(enviado, esperado):
                abort(400, description="La página caducó o el formulario no es válido. Recarga e intenta de nuevo.")

    @app.after_request
    def encabezados(respuesta):
        respuesta.headers.setdefault("Content-Security-Policy", POLITICA)
        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("X-Frame-Options", "DENY")
        respuesta.headers.setdefault("Referrer-Policy", "same-origin")
        respuesta.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
        if respuesta.mimetype == "text/html":
            respuesta.headers.setdefault("Cache-Control", "no-store")
        return respuesta
