"""Diagramas vectoriales de los manuales (reportlab.graphics), con la paleta de la aplicación."""
from __future__ import annotations

import math

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.pdfbase.pdfmetrics import stringWidth

from .estilo import (ACENTO, ACENTO_OSCURO, ACENTO_SUAVE, AVISO, BORDE, CREMA, CREMA_2, INFO, OK, SUAVE, TEXTO,
                     TEXTO_ANCHO, TINTA, TINTA_2)

BLANCO = colors.white
GRIS_INSIGNIA = colors.HexColor("#eeeae3")
OK_SUAVE = colors.HexColor("#e1f1e8")
AVISO_SUAVE = colors.HexColor("#fbf0d9")
INFO_SUAVE = colors.HexColor("#e4eaf7")
ERROR = colors.HexColor("#b23b3b")
ERROR_SUAVE = colors.HexColor("#f8e1e1")


def _caja(d, x, y, w, h, relleno, borde=None, radio=6, grosor=0.8):
    d.add(Rect(x, y, w, h, rx=radio, ry=radio, fillColor=relleno, strokeColor=borde, strokeWidth=grosor))


def _texto(d, x, y, texto, fuente="Sans", tam=8, color=TEXTO, ancla="start"):
    d.add(String(x, y, texto, fontName=fuente, fontSize=tam, fillColor=color, textAnchor=ancla))


def _flecha(d, x1, y1, x2, y2, color=ACENTO, grosor=1.1, punta=5, discontinua=False):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=grosor, strokeDashArray=[3, 2] if discontinua else None))
    angulo = math.atan2(y2 - y1, x2 - x1)
    izq = (x2 - punta * math.cos(angulo - 0.45), y2 - punta * math.sin(angulo - 0.45))
    der = (x2 - punta * math.cos(angulo + 0.45), y2 - punta * math.sin(angulo + 0.45))
    d.add(Polygon([x2, y2, *izq, *der], fillColor=color, strokeColor=color, strokeWidth=0.4))


def _pastilla(d, x, y, texto, relleno, color, fuente="Sans-Bold", tam=7.2, alto=14, margen=14):
    w = stringWidth(texto, fuente, tam) + margen
    _caja(d, x, y, w, alto, relleno, radio=alto / 2)
    _texto(d, x + w / 2, y + alto / 2 - tam * 0.34, texto, fuente, tam, color, "middle")
    return w


def _pastillas_a_la_derecha(d, x_fin, y, textos, relleno, color, fuente="Sans", tam=7, separacion=4, margen=12):
    """Una fila de pastillas que termina en x_fin (alineada a la derecha dentro de su caja)."""
    total = sum(stringWidth(t, fuente, tam) + margen for t in textos) + separacion * (len(textos) - 1)
    x = x_fin - total
    for t in textos:
        x += _pastilla(d, x, y, t, relleno, color, fuente, tam, margen=margen) + separacion
    return x_fin - total


def arquitectura(colecciones: dict | None = None) -> Drawing:
    """Capas de la aplicación, de la pantalla a MongoDB Atlas."""
    ancho, alto = TEXTO_ANCHO, 318
    d = Drawing(ancho, alto)
    x0, w = 96, ancho - 96
    capas = ["CLIENTE", "PRESENTACIÓN", "NEGOCIO", "ACCESO A DATOS", "NUBE"]
    filas = [alto - 46 - i * 66 for i in range(5)]          # y inferior de cada capa (alto 46)
    for etiqueta, y in zip(capas, filas):
        _texto(d, 0, y + 19, etiqueta, "Sans-Bold", 6.8, SUAVE)
        d.add(Line(0, y + 13, 70, y + 13, strokeColor=BORDE, strokeWidth=0.6))

    # Cliente
    y = filas[0]
    _caja(d, x0, y, w, 46, CREMA_2, BORDE)
    _texto(d, x0 + 14, y + 27, "Navegador (computadora o celular)", "Sans-Bold", 9, TINTA)
    _texto(d, x0 + 14, y + 13, "HTML generado en el servidor · estilos.css · app.js (confirmaciones) · sin bibliotecas externas",
           "Sans", 7.4, SUAVE)
    # Presentación
    y = filas[1]
    _caja(d, x0, y, w, 46, TINTA)
    _texto(d, x0 + 14, y + 29, "rrhh.web", "Mono", 9, BLANCO)
    _texto(d, x0 + 14, y + 13, "Jinja · formato.py · seguridad.py", "Sans", 7.2, colors.Color(1, 1, 1, alpha=0.72))
    _pastillas_a_la_derecha(d, x0 + w - 10, y + 16, ["panel", "empleados", "asistencia", "permisos", "reportes"],
                            TINTA_2, BLANCO, "Sans", 6.8)
    # Negocio
    y = filas[2]
    _caja(d, x0, y, w, 46, TINTA_2)
    _texto(d, x0 + 14, y + 29, "rrhh.servicios", "Mono", 9, BLANCO)
    _texto(d, x0 + 14, y + 13, "reglas: LFT, retardos, permisos", "Sans", 7.2, colors.Color(1, 1, 1, alpha=0.72))
    _pastillas_a_la_derecha(d, x0 + w - 10, y + 16, ["empleados", "asistencia", "permisos", "panel", "sistema"],
                            colors.HexColor("#3d4680"), BLANCO, "Sans", 6.8)
    # Acceso a datos
    y = filas[3]
    mitad = (w - 10) / 2
    _caja(d, x0, y, mitad, 46, CREMA, TINTA, grosor=0.9)
    _texto(d, x0 + 12, y + 27, "rrhh.db", "Mono", 9, TINTA)
    _texto(d, x0 + 12, y + 13, "un MongoClient por proceso, perezoso", "Sans", 7.2, SUAVE)
    _caja(d, x0 + mitad + 10, y, mitad, 46, CREMA, TINTA, grosor=0.9)
    _texto(d, x0 + mitad + 22, y + 27, "rrhh.indices", "Mono", 9, TINTA)
    _texto(d, x0 + mitad + 22, y + 13, "índices que exigen las consultas", "Sans", 7.2, SUAVE)
    # Nube
    y = filas[4]
    _caja(d, x0, y, w, 46, ACENTO_SUAVE, ACENTO, grosor=0.9)
    _texto(d, x0 + 14, y + 27, "MongoDB Atlas", "Sans-Bold", 9, ACENTO_OSCURO)
    _texto(d, x0 + 14, y + 13, "base rrhh_micro", "Mono", 7.4, ACENTO_OSCURO)
    conteos = colecciones or {}
    textos = [f"{n} · {conteos[n]:,}" if n in conteos else n for n in ("empleados", "asistencias", "permisos")]
    _pastillas_a_la_derecha(d, x0 + w - 10, y + 16, textos, BLANCO, ACENTO_OSCURO, "Sans-Bold", 7, separacion=6)

    # Flechas entre capas, con lo que viaja por cada una
    etiquetas = ["HTTP: GET y POST con token CSRF", "llamadas a funciones de Python", "find, update y aggregate",
                 "mongodb+srv:// cifrado con TLS"]
    for i, texto in enumerate(etiquetas):
        y1, y2 = filas[i], filas[i + 1] + 46
        _flecha(d, x0 + 40, y1 - 1, x0 + 40, y2 + 2)
        _texto(d, x0 + 50, (y1 + y2) / 2 - 3, texto, "Sans", 7.2, ACENTO_OSCURO)
    return d


def modelo_datos(conteos: dict | None = None) -> Drawing:
    """Las tres colecciones y cómo se relacionan por empleado_id."""
    ancho, alto = TEXTO_ANCHO, 330
    d = Drawing(ancho, alto)
    conteos = conteos or {}
    fila = 11.2

    def tarjeta(x, y_sup, w, nombre, campos):
        h = 24 + fila * len(campos) + 8
        y = y_sup - h
        _caja(d, x, y, w, h, BLANCO, BORDE, radio=7)
        _caja(d, x, y_sup - 24, w, 24, TINTA, radio=7)
        d.add(Rect(x, y_sup - 24, w, 8, fillColor=TINTA, strokeColor=None))   # esquinas rectas abajo
        _texto(d, x + 10, y_sup - 16, nombre, "Sans-Bold", 8.6, BLANCO)
        if nombre in conteos:
            _texto(d, x + w - 10, y_sup - 16, f"{conteos[nombre]:,} docs", "Sans", 7, colors.Color(1, 1, 1, alpha=0.7), "end")
        posiciones = {}
        for i, (campo, tipo) in enumerate(campos):
            yy = y_sup - 24 - 12 - i * fila
            clave = campo in ("_id", "empleado_id")
            _texto(d, x + 10, yy, campo, "Mono-Bold" if clave else "Mono", 7.3, ACENTO_OSCURO if clave else TINTA)
            _texto(d, x + w - 10, yy, tipo, "Sans", 6.8, SUAVE, "end")
            posiciones[campo] = yy + 2.5
        return posiciones

    emp = tarjeta(0, alto - 58, 176, "empleados", [
        ("_id", "ObjectId"), ("nombre", "texto"), ("puesto", "texto"), ("departamento", "texto"),
        ("correo", "texto"), ("telefono", "texto"), ("rfc", "texto · opcional"), ("nss", "texto · opcional"),
        ("turno", "texto · opcional"), ("salario_mensual", "número"), ("fecha_ingreso", "AAAA-MM-DD"),
        ("activo", "booleano"), ("lote", "solo carga masiva"), ("creado / actualizado", "fecha y hora")])
    asi = tarjeta(ancho - 196, alto, 196, "asistencias", [
        ("_id", "ObjectId"), ("empleado_id", "→ empleados._id"), ("fecha", "AAAA-MM-DD"), ("entrada", "HH:MM"),
        ("salida", "HH:MM o null"), ("turno", "texto"), ("retardo_min", "entero"), ("minutos_trabajados", "entero o null"),
        ("nombre · departamento", "copia")])
    per = tarjeta(ancho - 196, alto - 148, 196, "permisos", [
        ("_id", "ObjectId"), ("empleado_id", "→ empleados._id"), ("tipo", "Vacaciones · Permiso · …"),
        ("inicio · fin", "AAAA-MM-DD"), ("dias", "días hábiles"), ("motivo", "texto"),
        ("estado", "Pendiente · Aprobado · …"), ("creado · resuelto", "fecha y hora"), ("nombre · departamento", "copia")])

    # Relaciones: varias asistencias y varios permisos por empleado
    x_emp, x_der = 176, ancho - 196
    for destino in (asi, per):
        y_d = destino["empleado_id"]
        y_o = emp["_id"]
        medio = x_emp + 46
        d.add(Line(x_emp, y_o, medio, y_o, strokeColor=ACENTO, strokeWidth=1))
        d.add(Line(medio, y_o, medio, y_d, strokeColor=ACENTO, strokeWidth=1))
        _flecha(d, medio, y_d, x_der - 1, y_d, ACENTO, 1, 4.5)
        _texto(d, x_der - 8, y_d + 4, "N", "Sans-Bold", 7, ACENTO_OSCURO, "end")
    _texto(d, x_emp + 5, emp["_id"] + 4, "1", "Sans-Bold", 7, ACENTO_OSCURO)
    _texto(d, 0, 6, "Índice único en asistencias: (empleado_id, fecha) — un solo registro por persona y día.",
           "Sans", 7.4, SUAVE)
    return d


def validacion_permiso() -> Drawing:
    """Revisiones de una solicitud antes de guardarla como Pendiente."""
    ancho, alto = TEXTO_ANCHO, 312
    d = Drawing(ancho, alto)
    revisiones = [
        "¿El empleado existe y está activo? ¿El tipo es válido?",
        "¿Hay fecha de inicio y de fin, y el fin no es anterior?",
        "¿Abarca hasta 60 días y no empieza hace más de 30?",
        "¿El periodo incluye al menos un día hábil?",
        "¿No se cruza con otra solicitud pendiente o aprobada?",
        "Si son vacaciones: ¿cumplió un año y le alcanza el saldo?",
    ]
    w, h, paso = 268, 28, 40
    y = alto - h
    _caja(d, 0, y, w, h, CREMA_2, BORDE)
    _texto(d, 12, y + 10, "El formulario llega con su token CSRF", "Sans-Bold", 8.2, TINTA)
    error_y0, error_y1 = 40, alto - 60
    for i, texto in enumerate(revisiones):
        y_ant = y
        y = alto - h - (i + 1) * paso - 4
        _flecha(d, 40, y_ant, 40, y + h + 1)
        _caja(d, 0, y, w, h, BLANCO, TINTA, grosor=0.8)
        _texto(d, 12, y + 10, texto, "Sans", 8, TINTA)
        _texto(d, 50, y + h + 3, "sí", "Sans-Bold", 6.8, OK)
        _flecha(d, w + 1, y + h / 2, w + 44, y + h / 2, ERROR, 0.9, 4, discontinua=True)
        _texto(d, w + 8, y + h / 2 + 3, "no", "Sans-Bold", 6.8, ERROR)
    # Resultado correcto
    y_ant = y
    y = 4
    _flecha(d, 40, y_ant, 40, y + 30)
    _caja(d, 0, y, w, 29, OK_SUAVE, OK)
    _texto(d, 12, y + 11, "Se guarda con estado Pendiente y aparece en el panel", "Sans-Bold", 8, OK)
    # Resultado con errores
    x = w + 46
    _caja(d, x, error_y0, ancho - x, error_y1 - error_y0, ERROR_SUAVE, ERROR, grosor=0.8)
    lineas = ["No se guarda nada.", "", "La página vuelve con", "código 422, el mensaje", "junto al campo y lo",
              "que ya se había escrito.", "", "Ejemplo:", "«Se cruza con vacaciones", "del 2026-12-15 al", "2026-12-21 (aprobado).»"]
    for i, linea in enumerate(lineas):
        _texto(d, x + 10, error_y1 - 18 - i * 12, linea, "Sans-Bold" if i == 0 else "Sans", 7.8, ERROR if i == 0 else TEXTO)
    return d


def mapa_aplicacion() -> Drawing:
    """La barra superior y lo que hay en cada sección."""
    secciones = [
        ("Panel", ["Indicadores del día", "Plantilla por área", "Puntualidad", "Antigüedad", "Por atender"]),
        ("Empleados", ["Buscar y filtrar", "Ficha completa", "Alta y edición", "Baja y reactivación", "Eliminar"]),
        ("Asistencia", ["Entrada y salida", "Retardos", "Resumen del día", "Filtro por área"]),
        ("Permisos", ["Solicitar ausencia", "Saldo de vacaciones", "Aprobar o rechazar", "Filtrar por estado"]),
        ("Reportes", ["Asistencia", "Nómina por área", "Base de datos", "Descargas CSV"]),
    ]
    renglon, cabeza, hueco = 13, 22, 7
    caja_h = cabeza + 8 + renglon * max(len(c) for _, c in secciones)
    alto = 40 + 14 + caja_h + 18
    ancho = TEXTO_ANCHO
    d = Drawing(ancho, alto)

    # La barra superior, como en la aplicación: marca a la izquierda, pestañas a la derecha
    _caja(d, 0, alto - 40, ancho, 40, TINTA, radio=8)
    _caja(d, 10, alto - 32, 24, 24, ACENTO, radio=6)
    _texto(d, 42, alto - 19, "RRHH Micro", "Serif-Bold", 10, BLANCO)
    _texto(d, 42, alto - 30, "barra superior", "Sans", 6.6, colors.Color(1, 1, 1, alpha=0.6))
    x = ancho - 10
    for i, (titulo, _) in reversed(list(enumerate(secciones))):
        w_p = stringWidth(titulo, "Sans-Bold", 7.6) + 18
        x -= w_p
        _caja(d, x, alto - 29, w_p, 18, ACENTO if i == 0 else TINTA_2, radio=9)
        _texto(d, x + w_p / 2, alto - 22.6, titulo, "Sans-Bold", 7.6, BLANCO, "middle")
        x -= 5

    # Una tarjeta por sección, con su nombre como encabezado
    col = (ancho - hueco * 4) / 5
    y_sup = alto - 40 - 14
    for i, (titulo, cosas) in enumerate(secciones):
        x = i * (col + hueco)
        color = ACENTO if i == 0 else TINTA_2
        _caja(d, x, y_sup - caja_h, col, caja_h, BLANCO, BORDE, radio=6)
        _caja(d, x, y_sup - cabeza, col, cabeza, color, radio=6)
        d.add(Rect(x, y_sup - cabeza, col, 6, fillColor=color, strokeColor=None))
        _texto(d, x + 9, y_sup - 14.5, titulo, "Sans-Bold", 8, BLANCO)
        largo = max(stringWidth(c, "Sans", 7.1) for c in cosas)
        tam = min(7.1, 7.1 * (col - 20) / largo)
        for j, cosa in enumerate(cosas):
            y = y_sup - cabeza - 14 - j * renglon
            _texto(d, x + 8, y, "•", "Sans-Bold", 7.4, ACENTO)
            _texto(d, x + 15, y, cosa, "Sans", tam, TEXTO)
    _texto(d, 0, 3, "La sección activa se pinta en terracota. En las páginas, los botones terracota hacen la acción "
                    "principal y los blancos son secundarios.", "Sans", 7.2, SUAVE)
    return d


def estados_asistencia(tolerancia: int) -> Drawing:
    """De «Sin registro» a «Jornada completa»: lo que muestra la columna Estado."""
    ancho, alto = TEXTO_ANCHO, 140
    d = Drawing(ancho, alto)

    def insignia(x, y, texto, relleno, color):
        return _pastilla(d, x, y, texto, relleno, color, "Sans-Bold", 7.6, 18)

    y_med, y_arr, y_abj = 62, 104, 20
    w0 = insignia(0, y_med, "Sin registro", GRIS_INSIGNIA, colors.HexColor("#5d6070"))
    x1 = 196
    w_turno = insignia(x1, y_arr, "En turno", INFO_SUAVE, INFO)
    w_retardo = insignia(x1, y_abj, "Retardo · 25 min", AVISO_SUAVE, colors.HexColor("#8d5c12"))
    x2 = 352
    insignia(x2, y_arr, "Jornada completa", OK_SUAVE, OK)
    insignia(x2, y_abj, "Completa · 25 min tarde", AVISO_SUAVE, colors.HexColor("#8d5c12"))
    _flecha(d, w0 + 3, y_med + 12, x1 - 4, y_arr + 8)
    _flecha(d, w0 + 3, y_med + 6, x1 - 4, y_abj + 10)
    # cada etiqueta del lado de afuera de su flecha, para que la línea no la cruce
    _texto(d, w0 + 10, y_arr + 2, "Entrada a tiempo", "Sans", 7.2, ACENTO_OSCURO)
    _texto(d, w0 + 10, y_abj + 2, f"Entrada con más de {tolerancia} min", "Sans", 7.2, ACENTO_OSCURO)
    _flecha(d, x1 + w_turno + 6, y_arr + 9, x2 - 4, y_arr + 9)
    _flecha(d, x1 + w_retardo + 6, y_abj + 9, x2 - 4, y_abj + 9)
    _texto(d, (x1 + w_turno + x2) / 2, y_arr + 14, "Salida", "Sans", 7.2, ACENTO_OSCURO, "middle")
    _texto(d, (x1 + w_retardo + x2) / 2, y_abj + 14, "Salida", "Sans", 7.2, ACENTO_OSCURO, "middle")
    _texto(d, 0, 2, "Un empleado solo puede tener un registro por día; la salida calcula el tiempo trabajado.",
           "Sans", 7.4, SUAVE)
    return d


def ciclo_permiso() -> Drawing:
    ancho, alto = TEXTO_ANCHO, 54
    d = Drawing(ancho, alto)
    w = _pastilla(d, 0, 18, "Pendiente", AVISO_SUAVE, colors.HexColor("#8d5c12"), "Sans-Bold", 7.8, 18)
    _pastilla(d, 190, 36, "Aprobado", OK_SUAVE, OK, "Sans-Bold", 7.8, 18)
    _pastilla(d, 190, 0, "Rechazado", ERROR_SUAVE, ERROR, "Sans-Bold", 7.8, 18)
    _flecha(d, w + 3, 30, 186, 45)
    _flecha(d, w + 3, 24, 186, 9)
    _texto(d, w + 30, 43, "botón Aprobar", "Sans", 7.2, ACENTO_OSCURO)
    _texto(d, w + 30, 4, "botón Rechazar", "Sans", 7.2, ACENTO_OSCURO)
    _caja(d, 300, 5, ancho - 300, 44, CREMA, None)
    _texto(d, 310, 32, "Una solicitud resuelta ya no cambia:", "Sans-Bold", 7.4, TINTA)
    _texto(d, 310, 20, "si dos personas la atienden a la vez,", "Sans", 7.4, TEXTO)
    _texto(d, 310, 10, "solo cuenta la primera.", "Sans", 7.4, TEXTO)
    return d
