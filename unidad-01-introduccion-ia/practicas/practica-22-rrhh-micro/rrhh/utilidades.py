"""Funciones pequeñas que usan todos los servicios: fechas, identificadores, búsqueda y paginación."""
from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from math import ceil

from . import config as cfg

MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


# --- Fechas ----------------------------------------------------------------
def reloj_fijo() -> datetime | None:
    """RRHH_FECHA="2026-12-03 13:00" detiene el reloj en ese momento (solo para demostraciones y capturas).

    Con solo la fecha («2026-12-03») se usa la 1:00 p. m.; un valor que no es fecha se ignora."""
    texto = os.getenv("RRHH_FECHA", "").strip()
    try:
        momento = datetime.fromisoformat(texto)
    except ValueError:
        return None
    return momento.replace(tzinfo=None) if len(texto) > 10 else momento.replace(hour=13)


def ahora() -> datetime:
    """Hora local de la empresa (no la del servidor, que puede estar en UTC)."""
    return reloj_fijo() or datetime.now(cfg.ZONA).replace(tzinfo=None)


def hoy() -> date:
    return ahora().date()


def leer_fecha(texto) -> date | None:
    try:
        return date.fromisoformat(str(texto).strip())
    except (TypeError, ValueError):
        return None


def sumar_anios(fecha: date, anios: int) -> date:
    """Aniversario; quien entró un 29 de febrero cumple el 28 en años no bisiestos."""
    try:
        return fecha.replace(year=fecha.year + anios)
    except ValueError:
        return fecha.replace(year=fecha.year + anios, day=28)


def anios_cumplidos(desde: date, hasta: date) -> int:
    anios = hasta.year - desde.year
    return anios - 1 if sumar_anios(desde, anios) > hasta else anios


def dias_habiles(inicio: date, fin: date) -> int:
    """Días laborales (lunes a viernes por omisión) entre dos fechas, ambas incluidas."""
    if fin < inicio:
        return 0
    return sum(1 for n in range((fin - inicio).days + 1)
               if (inicio + timedelta(days=n)).weekday() in cfg.DIAS_LABORALES)


def fecha_corta(valor) -> str:
    fecha = valor if isinstance(valor, date) else leer_fecha(valor)
    return f"{fecha.day} {MESES[fecha.month - 1]} {fecha.year}" if fecha else "—"


def fecha_larga(fecha: date) -> str:
    return f"{DIAS[fecha.weekday()]} {fecha.day} {MESES[fecha.month - 1]} {fecha.year}"


def dia_semana(valor) -> str:
    """«Vie 20 nov»: para columnas de fecha que deben caber en una línea."""
    fecha = valor if isinstance(valor, date) else leer_fecha(valor)
    return f"{DIAS[fecha.weekday()][:3].capitalize()} {fecha.day} {MESES[fecha.month - 1]}" if fecha else "—"


def periodo(inicio, fin) -> str:
    """Rango de fechas sin repetir mes ni año: «15–21 dic 2026», «25 nov – 1 dic 2026»."""
    a = inicio if isinstance(inicio, date) else leer_fecha(inicio)
    b = fin if isinstance(fin, date) else leer_fecha(fin)
    if not a or not b or a == b:
        return fecha_corta(a or b)
    if a.year != b.year:
        return f"{fecha_corta(a)} – {fecha_corta(b)}"
    if a.month != b.month:
        return f"{a.day} {MESES[a.month - 1]} – {fecha_corta(b)}"
    return f"{a.day}–{fecha_corta(b)}"


def minutos(hhmm: str | None) -> int | None:
    try:
        h, m = str(hhmm).split(":")
        return int(h) * 60 + int(m)
    except (AttributeError, ValueError):
        return None


def duracion(total_minutos) -> str:
    if total_minutos is None:
        return "—"
    h, m = divmod(int(total_minutos), 60)
    return f"{h} h {m:02d} min"


# --- Identificadores -------------------------------------------------------
def oid(valor):
    """ObjectId a partir de texto o None si no es válido (la ruta decide si responde 404)."""
    from bson import ObjectId
    from bson.errors import InvalidId

    try:
        return ObjectId(str(valor))
    except (InvalidId, TypeError):
        return None


# --- Búsqueda --------------------------------------------------------------
def filtro_texto(q: str, campos: list[str]) -> dict:
    """Búsqueda sin distinguir mayúsculas. re.escape evita que «(» o «*» rompan la consulta."""
    patron = {"$regex": re.escape(q), "$options": "i"}
    return {"$or": [{campo: patron} for campo in campos]}


def entero(valor, predeterminado: int = 1, minimo: int = 1) -> int:
    try:
        return max(minimo, int(valor))
    except (TypeError, ValueError):
        return predeterminado


# --- Paginación ------------------------------------------------------------
@dataclass
class Pagina:
    elementos: list
    pagina: int
    paginas: int
    total: int
    por_pagina: int
    numeros: list = field(default_factory=list)

    @property
    def desde(self) -> int:
        return 0 if not self.total else (self.pagina - 1) * self.por_pagina + 1

    @property
    def hasta(self) -> int:
        return min(self.total, self.pagina * self.por_pagina)


def ventana(pagina: int, paginas: int, vecinas: int = 2) -> list:
    """Números a mostrar: la primera, la última y las cercanas a la actual; None marca un salto."""
    visibles = sorted({1, paginas, *range(max(1, pagina - vecinas), min(paginas, pagina + vecinas) + 1)})
    salida, previo = [], 0
    for n in visibles:
        if n - previo > 1:
            salida.append(None)
        salida.append(n)
        previo = n
    return salida


def paginar(coleccion, filtro: dict, orden: list, pagina: int, por_pagina: int = cfg.POR_PAGINA,
            proyeccion: dict | None = None, total: int | None = None) -> Pagina:
    """Trae solo los documentos de la página pedida, nunca toda la colección."""
    if total is None:
        total = coleccion.count_documents(filtro) if filtro else coleccion.estimated_document_count()
    paginas = max(1, ceil(total / por_pagina))
    pagina = min(max(1, pagina), paginas)
    cursor = coleccion.find(filtro, proyeccion).sort(orden).skip((pagina - 1) * por_pagina).limit(por_pagina)
    return Pagina(list(cursor), pagina, paginas, total, por_pagina, ventana(pagina, paginas))
