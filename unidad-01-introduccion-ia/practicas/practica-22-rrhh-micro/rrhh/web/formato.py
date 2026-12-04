"""Filtros de Jinja: dinero, números, fechas, iniciales y tono de cada departamento."""
from __future__ import annotations

from .. import config as cfg
from ..utilidades import dia_semana, duracion, fecha_corta, fecha_larga, hoy, periodo


def moneda(valor) -> str:
    try:
        return f"${float(valor):,.2f}"
    except (TypeError, ValueError):
        return "—"


def moneda_compacta(valor) -> str:
    """Montos de millones en forma corta para los indicadores: $1,296.9 M."""
    try:
        cantidad = float(valor)
    except (TypeError, ValueError):
        return "—"
    return f"${cantidad / 1e6:,.1f} M" if abs(cantidad) >= 1e6 else moneda(cantidad)


def numero(valor, decimales: int = 0) -> str:
    try:
        return f"{float(valor):,.{decimales}f}"
    except (TypeError, ValueError):
        return "—"


def iniciales(nombre: str) -> str:
    partes = [p for p in str(nombre or "").split() if p[:1].isalpha()]
    return (partes[0][0] + (partes[1][0] if len(partes) > 1 else "")).upper() if partes else "?"


def tono(departamento: str) -> str:
    """Clase CSS con el color del departamento (avatares y barras)."""
    try:
        return f"tono-{cfg.DEPARTAMENTOS.index(departamento)}"
    except ValueError:
        return "tono-x"


def instalar(app) -> None:
    app.add_template_filter(moneda)
    app.add_template_filter(moneda_compacta)
    app.add_template_filter(periodo)
    app.add_template_filter(dia_semana)
    app.add_template_filter(numero)
    app.add_template_filter(iniciales)
    app.add_template_filter(tono)
    app.add_template_filter(fecha_corta, "fecha")
    app.add_template_filter(duracion)
    app.jinja_env.globals.update(cfg=cfg, hoy=hoy, fecha_larga=fecha_larga)
