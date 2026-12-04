"""Diseño de los manuales de RRHH Micro: fuentes, colores, páginas y piezas reutilizables.

Sigue la identidad de la aplicación web: azul tinta y terracota sobre papel cálido, títulos con
serifa (Georgia) y texto sin serifa (Segoe UI). Si esas fuentes no están instaladas (Linux sin
Windows) se usan Liberation o DejaVu, así el PDF se puede generar en cualquier equipo.

El contenido se escribe con un marcado mínimo: `código`, **negritas** y *cursivas*.
"""
from __future__ import annotations

import io
import re
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Flowable, Frame, Image, KeepTogether, ListFlowable, ListItem,
                                NextPageTemplate, PageBreak, PageTemplate, Paragraph, Spacer, Table, TableStyle,
                                XPreformatted)

# ---------------------------------------------------------------------------
# Página y colores
# ---------------------------------------------------------------------------
ANCHO, ALTO = letter                                   # carta: el tamaño de papel de uso común en México
MARGEN_IZQ, MARGEN_DER, MARGEN_SUP, MARGEN_INF = 76, 68, 86, 76
TEXTO_ANCHO = ANCHO - MARGEN_IZQ - MARGEN_DER

TINTA = colors.HexColor("#1d2340")
TINTA_2 = colors.HexColor("#2c3462")
ACENTO = colors.HexColor("#c8553d")
ACENTO_OSCURO = colors.HexColor("#a7432e")
ACENTO_SUAVE = colors.HexColor("#f7e4dd")
CREMA = colors.HexColor("#f6f2ec")
CREMA_2 = colors.HexColor("#fbf8f3")
PISTA = colors.HexColor("#ebe3d7")
BORDE = colors.HexColor("#e6dfd4")
TEXTO = colors.HexColor("#262a3b")
SUAVE = colors.HexColor("#6b6f80")
OK = colors.HexColor("#2f7d5b")
AVISO = colors.HexColor("#b7791f")
INFO = colors.HexColor("#3d5a99")
MORADO = colors.HexColor("#8a4f9e")
TONOS = [INFO, AVISO, MORADO, OK, ACENTO]              # mismo orden que los departamentos en la web

# ---------------------------------------------------------------------------
# Fuentes
# ---------------------------------------------------------------------------
WINDOWS = [Path("/mnt/c/Windows/Fonts"), Path("C:/Windows/Fonts")]
LIBERATION = [Path("/usr/share/fonts/truetype/liberation"), Path("/usr/share/fonts/liberation")]
DEJAVU = [Path("/usr/share/fonts/truetype/dejavu"), Path("/usr/share/fonts/dejavu")]
OPCIONES = {
    "Serif": [(WINDOWS, ("georgia.ttf", "georgiab.ttf", "georgiai.ttf", "georgiaz.ttf")),
              (LIBERATION, ("LiberationSerif-Regular.ttf", "LiberationSerif-Bold.ttf", "LiberationSerif-Italic.ttf",
                            "LiberationSerif-BoldItalic.ttf")),
              (DEJAVU, ("DejaVuSerif.ttf", "DejaVuSerif-Bold.ttf", "DejaVuSerif-Italic.ttf", "DejaVuSerif-BoldItalic.ttf"))],
    "Sans": [(WINDOWS, ("segoeui.ttf", "segoeuib.ttf", "segoeuii.ttf", "segoeuiz.ttf")),
             (LIBERATION, ("LiberationSans-Regular.ttf", "LiberationSans-Bold.ttf", "LiberationSans-Italic.ttf",
                           "LiberationSans-BoldItalic.ttf")),
             (DEJAVU, ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf", "DejaVuSans-BoldOblique.ttf"))],
    "Mono": [(WINDOWS, ("consola.ttf", "consolab.ttf", "consolai.ttf", "consolaz.ttf")),
             (LIBERATION, ("LiberationMono-Regular.ttf", "LiberationMono-Bold.ttf", "LiberationMono-Italic.ttf",
                           "LiberationMono-BoldItalic.ttf")),
             (DEJAVU, ("DejaVuSansMono.ttf", "DejaVuSansMono-Bold.ttf", "DejaVuSansMono-Oblique.ttf",
                       "DejaVuSansMono-BoldOblique.ttf"))],
    "Sans-Light": [(WINDOWS, ("segoeuil.ttf",)), (LIBERATION, ("LiberationSans-Regular.ttf",)),
                   (DEJAVU, ("DejaVuSans-ExtraLight.ttf",))],
}


def _buscar(carpetas, archivos):
    for carpeta in carpetas:
        rutas = [carpeta / a for a in archivos]
        if all(r.is_file() for r in rutas):
            return rutas
    return None


def registrar_fuentes() -> dict:
    usadas = {}
    for familia, opciones in OPCIONES.items():
        rutas = next((r for carpetas, archivos in opciones if (r := _buscar(carpetas, archivos))), None)
        if not rutas:
            raise SystemExit(f"No encontré una fuente para «{familia}»: instala fonts-liberation o fonts-dejavu.")
        if len(rutas) == 1:
            pdfmetrics.registerFont(TTFont(familia, str(rutas[0])))
        else:
            nombres = [familia, f"{familia}-Bold", f"{familia}-Italic", f"{familia}-BoldItalic"]
            for nombre, ruta in zip(nombres, rutas):
                pdfmetrics.registerFont(TTFont(nombre, str(ruta)))
            pdfmetrics.registerFontFamily(familia, normal=nombres[0], bold=nombres[1], italic=nombres[2],
                                          boldItalic=nombres[3])
        usadas[familia] = rutas[0].name
    return usadas


FUENTES = registrar_fuentes()


# ---------------------------------------------------------------------------
# Estilos de párrafo
# ---------------------------------------------------------------------------
def _estilo(nombre, **kw):
    base = {"fontName": "Sans", "fontSize": 10, "leading": 15.4, "textColor": TEXTO}
    base.update(kw)
    return ParagraphStyle(nombre, **base)


E = {
    "cuerpo": _estilo("cuerpo", spaceAfter=7),
    "entrada": _estilo("entrada", fontName="Serif-Italic", fontSize=11.6, leading=17.4, textColor=TINTA_2, spaceAfter=10),
    "h2": _estilo("h2", fontName="Serif-Bold", fontSize=15.5, leading=20, textColor=TINTA, spaceBefore=17,
                  spaceAfter=7, keepWithNext=1),
    "h3": _estilo("h3", fontName="Sans-Bold", fontSize=10.6, leading=14, textColor=TINTA_2, spaceBefore=10,
                  spaceAfter=4, keepWithNext=1),
    "lista": _estilo("lista", spaceAfter=3),
    "paso": _estilo("paso", leading=15),
    "celda": _estilo("celda", fontSize=8.8, leading=12.4),
    "celda_der": _estilo("celda_der", fontSize=8.8, leading=12.4, alignment=TA_RIGHT),
    "celda_fuerte": _estilo("celda_fuerte", fontName="Sans-Bold", fontSize=8.8, leading=12.4, textColor=TINTA),
    "celda_mono": _estilo("celda_mono", fontName="Mono", fontSize=8.2, leading=12.2, textColor=ACENTO_OSCURO),
    "celda_cab": _estilo("celda_cab", fontName="Sans-Bold", fontSize=7.5, leading=10, textColor=TINTA),
    "celda_cab_der": _estilo("celda_cab_der", fontName="Sans-Bold", fontSize=7.5, leading=10, textColor=TINTA,
                             alignment=TA_RIGHT),
    "pie": _estilo("pie", fontName="Serif-Italic", fontSize=8.9, leading=12.4, textColor=SUAVE, spaceBefore=6),
    "nota": _estilo("nota", fontSize=9.2, leading=13.8),
    "nota_etq": _estilo("nota_etq", fontName="Sans-Bold", fontSize=7.2, leading=13.8),
    "codigo": _estilo("codigo", fontName="Mono", fontSize=7.9, leading=10.9, textColor=TINTA),
    "codigo_etq": _estilo("codigo_etq", fontName="Sans-Bold", fontSize=7.6, leading=10, textColor=ACENTO_OSCURO,
                          spaceBefore=2, spaceAfter=3, keepWithNext=1),
    "cifra": _estilo("cifra", fontName="Sans-Bold", fontSize=19, leading=24, textColor=TINTA),
    "cifra_etq": _estilo("cifra_etq", fontSize=8.4, leading=11.4, textColor=SUAVE),
    "termino": _estilo("termino", fontName="Sans-Bold", fontSize=9.2, leading=13.4, textColor=TINTA),
    "definicion": _estilo("definicion", fontSize=9.2, leading=13.4),
    "cap_titulo": _estilo("cap_titulo", fontName="Serif-Bold", fontSize=27, leading=32, textColor=TINTA),
    "cap_intro": _estilo("cap_intro", fontName="Sans", fontSize=11.2, leading=17, textColor=SUAVE),
    "indice_titulo": _estilo("indice_titulo", fontName="Serif-Bold", fontSize=27, leading=32, textColor=TINTA,
                             spaceAfter=4),
    "indice_cap": _estilo("indice_cap", fontName="Serif-Bold", fontSize=12.4, leading=16, textColor=TINTA),
    "indice_sec": _estilo("indice_sec", fontSize=9.2, leading=13, textColor=TEXTO),
    "indice_pag": _estilo("indice_pag", fontName="Sans-Bold", fontSize=9.6, leading=16, alignment=TA_RIGHT,
                          textColor=TINTA),
    "indice_pag_sec": _estilo("indice_pag_sec", fontSize=9.2, leading=13, alignment=TA_RIGHT, textColor=SUAVE),
    "indice_num": _estilo("indice_num", fontName="Sans-Light", fontSize=19, leading=22, textColor=ACENTO),
    "centro": _estilo("centro", alignment=TA_CENTER),
}
CABEZAS = ("h2", "h3", "codigo_etq")      # estilos que nunca deben quedar solos al pie de una página


# ---------------------------------------------------------------------------
# Marcado mínimo
# ---------------------------------------------------------------------------
def md(texto: str) -> str:
    """`código`, **negrita** y *cursiva* a las etiquetas de Paragraph (el resto se escapa)."""
    codigos = []

    def guardar(m):
        codigos.append(f'<font name="Mono" color="#a7432e">{m.group(1)}</font>')
        return f"\x00{len(codigos) - 1}\x00"

    texto = re.sub(r"`([^`]+)`", guardar, escape(str(texto)))
    texto = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", texto)
    texto = re.sub(r"(?<![\w*])\*(?=\S)(.+?)(?<=\S)\*(?![\w*])", r"<i>\1</i>", texto)
    return re.sub(r"\x00(\d+)\x00", lambda m: codigos[int(m.group(1))], texto)


def resaltar(linea: str) -> str:
    """Línea de código escapada, con los comentarios en gris."""
    linea = escape(linea)
    m = re.search(r"(^\s*#|\s{2}#\s|^\s*//|\s{2}//\s)", linea)
    if not m:
        return linea
    i = m.start() if not m.group(0).startswith(" " * 2) else m.start() + 2
    return f'{linea[:i]}<font color="#8b8f9f">{linea[i:]}</font>'


# ---------------------------------------------------------------------------
# Piezas que se dibujan a mano
# ---------------------------------------------------------------------------
class MarcaEncabezado(Flowable):
    """No ocupa espacio: cambia el texto del encabezado a partir de la página donde aparece."""

    def __init__(self, texto):
        super().__init__()
        self.texto = texto

    def wrap(self, *_):
        return 0, 0

    def draw(self):
        self.canv._rrhh_capitulo = self.texto


class Capitulo(Flowable):
    """Apertura de capítulo: número grande en terracota, título con serifa y entrada."""

    def __init__(self, numero: int, titulo: str, intro: str = ""):
        super().__init__()
        self.numero, self.titulo = numero, titulo
        self.clave_indice = f"cap-{numero}"
        self.p_titulo = Paragraph(md(titulo), E["cap_titulo"])
        self.p_intro = Paragraph(md(intro), E["cap_intro"]) if intro else None

    def wrap(self, ancho, alto):
        self.ancho = ancho
        self.h_titulo = self.p_titulo.wrap(ancho * 0.9, alto)[1]
        self.h_intro = self.p_intro.wrap(ancho * 0.88, alto)[1] if self.p_intro else 0
        self.alto = 100 + self.h_titulo + (16 + self.h_intro if self.p_intro else 0) + 30
        return ancho, self.alto

    def draw(self):
        c = self.canv
        c._rrhh_capitulo = self.titulo
        c._rrhh_apertura = c.getPageNumber()
        y = self.alto
        texto = c.beginText(0, y - 9)
        texto.setFont("Sans-Bold", 7.6)
        texto.setFillColor(SUAVE)
        texto.setCharSpace(1.8)
        texto.textOut("CAPÍTULO")
        texto.setCharSpace(0)              # el espaciado es estado del PDF: si no se regresa, contagia lo demás
        c.drawText(texto)
        c.setFont("Sans-Light", 66)
        c.setFillColor(ACENTO)
        c.drawString(-4, y - 74, f"{self.numero:02d}")
        c.setStrokeColor(ACENTO)
        c.setLineWidth(2.4)
        c.line(0, y - 90, 48, y - 90)
        self.p_titulo.drawOn(c, 0, y - 100 - self.h_titulo)
        if self.p_intro:
            self.p_intro.drawOn(c, 0, y - 100 - self.h_titulo - 16 - self.h_intro)
        c.setStrokeColor(BORDE)
        c.setLineWidth(0.6)
        c.line(0, 10, self.ancho, 10)


class Titulo(Paragraph):
    """Título de sección numerado que también aparece en el índice."""

    def __init__(self, numero: str, texto: str, clave: str):
        super().__init__(f'<font name="Sans-Bold" color="#c8553d">{numero}</font>&nbsp;&nbsp;&nbsp;{md(texto)}', E["h2"])
        self.clave_indice = clave


class Circulo(Flowable):
    """Número de paso dentro de un círculo terracota."""

    def __init__(self, numero):
        super().__init__()
        self.numero = str(numero)

    def wrap(self, *_):
        return 18, 16

    def draw(self):
        c = self.canv
        c.setFillColor(ACENTO)
        c.circle(8.5, 7.2, 8.5, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Sans-Bold", 8.6)
        c.drawCentredString(8.5, 4.1, self.numero)


class Tabla(Table):
    """Tabla que nunca deja filas sueltas al pie o al principio de una página.

    `arriba` y `abajo` son las filas mínimas (sin contar el encabezado) que deben quedar en cada parte;
    los bloques de código piden más para que un listado no se corte tras dos o tres líneas.
    """

    def __init__(self, *args, arriba=2, abajo=2, **kw):
        super().__init__(*args, **kw)
        self.arriba, self.abajo = arriba, abajo

    def split(self, availWidth, availHeight):
        partes = super().split(availWidth, availHeight)
        if len(partes) != 2:
            return partes
        cab = self.repeatRows if isinstance(self.repeatRows, int) else len(self.repeatRows)
        primera = len(partes[0]._cellvalues) - cab
        segunda = len(partes[1]._cellvalues) - cab
        if segunda < self.abajo:
            # se recorta la primera parte para que pasen a la siguiente página las filas que faltan
            primera -= self.abajo - segunda
            if primera < self.arriba:
                return []
            partes = super().split(availWidth, sum(self._rowHeights[:cab + primera]) + 0.5)
        if primera < self.arriba:
            return []                                   # toda la tabla pasa a la página siguiente
        for parte in partes:
            parte.arriba, parte.abajo = self.arriba, self.abajo
        return partes


class Figura(Flowable):
    """Captura o diagrama con su pie y, si lo hay, el título de sección que lo precede.

    Si no cabe en lo que queda de la página se reduce (hasta `minimo`) antes de pasar a la siguiente;
    así una figura que falla por unos puntos no deja media página en blanco.
    """

    def __init__(self, contenido, pie, ancho, alto, titulo=None, marco=True, minimo=0.8):
        super().__init__()
        self.contenido, self.pie, self.titulo = contenido, pie, titulo
        self.ancho0, self.alto0, self.marco, self.minimo = ancho, alto, marco, minimo
        self.escala = 1.0
        if titulo is not None and getattr(titulo, "clave_indice", None):
            self.clave_indice = titulo.clave_indice

    def wrap(self, ancho, alto):
        self.h_titulo = self.titulo.wrap(ancho, 1e6)[1] if self.titulo else 0
        self.h_pie = self.pie.wrap(ancho, 1e6)[1]
        borde = 1.6 if self.marco else 0
        fijo = self.h_titulo + (self.titulo.style.spaceAfter if self.titulo else 0) + borde + \
            self.pie.style.spaceBefore + self.h_pie
        self.escala = 1.0
        if fijo + self.alto0 > alto:
            escala = (alto - fijo) / self.alto0
            if escala >= self.minimo:
                self.escala = escala
        self.w, self.h = self.ancho0 * self.escala, self.alto0 * self.escala
        self.alto = fijo + self.h
        return ancho, self.alto

    def getSpaceBefore(self):
        return self.titulo.style.spaceBefore if self.titulo else 4

    def getSpaceAfter(self):
        return 10

    def draw(self):
        c = self.canv
        y = self.alto
        if self.titulo:
            y -= self.h_titulo
            self.titulo.drawOn(c, 0, y)
            y -= self.titulo.style.spaceAfter
        if self.marco:
            y -= self.h + 1.6
            c.drawImage(str(self.contenido), 0.8, y + 0.8, self.w, self.h)
            c.setStrokeColor(BORDE)
            c.setLineWidth(0.7)
            c.rect(0, y, self.w + 1.6, self.h + 1.6, stroke=1, fill=0)
        else:
            y -= self.h
            c.saveState()
            c.translate(0, y)
            c.scale(self.escala, self.escala)
            self.contenido.drawOn(c, 0, 0)
            c.restoreState()
        self.pie.drawOn(c, 0, y - self.pie.style.spaceBefore - self.h_pie)


class ConTitulo(Flowable):
    """Títulos pegados al bloque que los sigue (tabla, nota, pasos, código…).

    keepWithNext solo une un título con el flowable inmediato, que suele ser un Spacer, y así el título
    podía quedar solo al pie de la página. Aquí los títulos viajan con la primera parte del bloque; si el
    bloque no se puede partir en lo que queda de la página, todo pasa a la siguiente.
    """

    def __init__(self, cabezas, bloque, antes=0):
        super().__init__()
        self.cabezas, self.bloque, self.antes = cabezas, bloque, antes
        claves = [c.clave_indice for c in cabezas if getattr(c, "clave_indice", None)]
        if claves:
            self.clave_indice = claves[0]

    def wrap(self, ancho, alto):
        self.posiciones, y = [], 0
        for i, cabeza in enumerate(self.cabezas):
            if i:
                y += max(self.cabezas[i - 1].style.spaceAfter, cabeza.style.spaceBefore)
            h = cabeza.wrap(ancho, 1e6)[1]
            self.posiciones.append((cabeza, y, h))
            y += h
        self.h_cabezas = y + self.cabezas[-1].style.spaceAfter + self.antes
        self.ancho = ancho
        self.w_bloque, self.h_bloque = self.bloque.wrap(ancho, max(alto - self.h_cabezas, 0))
        return ancho, self.h_cabezas + self.h_bloque

    def getSpaceBefore(self):
        return self.cabezas[0].getSpaceBefore()

    def getSpaceAfter(self):
        return self.bloque.getSpaceAfter()

    def split(self, ancho, alto):
        self.wrap(ancho, alto)
        partes = self.bloque.split(ancho, alto - self.h_cabezas)
        if len(partes) < 2:
            return []
        return [ConTitulo(self.cabezas, partes[0], self.antes), *partes[1:]]

    def draw(self):
        total = self.h_cabezas + self.h_bloque
        for cabeza, y, h in self.posiciones:
            cabeza.drawOn(self.canv, 0, total - y - h)
        self.bloque.drawOn(self.canv, 0, 0, _sW=self.ancho - self.w_bloque)


# ---------------------------------------------------------------------------
# El manual: acumula la historia (flowables) y numera capítulos, secciones y figuras
# ---------------------------------------------------------------------------
class Manual:
    def __init__(self, datos: dict, capturas: Path):
        self.datos = datos
        self.capturas = capturas
        self.historia: list = []
        self.entradas: list = []          # (nivel, clave, numero, texto) para el índice
        self.cap = self.sec = self.fig = 0

    # --- estructura -------------------------------------------------------
    def capitulo(self, titulo, intro=""):
        self.cap += 1
        self.sec = 0
        self.historia += [PageBreak(), Capitulo(self.cap, titulo, intro)]
        self.entradas.append((0, f"cap-{self.cap}", f"{self.cap:02d}", titulo))

    def seccion(self, titulo):
        self.sec += 1
        numero, clave = f"{self.cap}.{self.sec}", f"sec-{self.cap}-{self.sec}"
        self.historia.append(Titulo(numero, titulo, clave))
        self.entradas.append((1, clave, numero, titulo))

    def subtitulo(self, texto):
        self.historia.append(Paragraph(md(texto), E["h3"]))

    # --- texto --------------------------------------------------------------
    def p(self, *parrafos):
        self.historia += [Paragraph(md(t), E["cuerpo"]) for t in parrafos]

    def entrada(self, texto):
        self.historia.append(Paragraph(md(texto), E["entrada"]))

    def lista(self, elementos, numerada=False):
        items = [ListItem(Paragraph(md(t), E["lista"]), leftIndent=15) for t in elementos]
        opciones = {"bulletType": "1", "bulletFormat": "%s."} if numerada else {"bulletType": "bullet", "start": "•"}
        self.historia.append(ListFlowable(items, leftIndent=15, bulletColor=ACENTO, bulletFontName="Sans-Bold",
                                          bulletFontSize=9.4, spaceAfter=7, **opciones))

    def pasos(self, elementos):
        filas = [[Circulo(i), Paragraph(md(t), E["paso"])] for i, t in enumerate(elementos, 1)]
        t = Tabla(filas, colWidths=[27, TEXTO_ANCHO - 27])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
        self._bloque(t, despues=4)

    def nota(self, texto, tipo="nota"):
        etiqueta, color = {"nota": ("NOTA", INFO), "importante": ("IMPORTANTE", ACENTO_OSCURO),
                           "consejo": ("CONSEJO", OK), "seguridad": ("SEGURIDAD", TINTA)}[tipo]
        estilo_etq = ParagraphStyle("etq", parent=E["nota_etq"], textColor=color)
        t = Table([[Paragraph(etiqueta, estilo_etq), Paragraph(md(texto), E["nota"])]],
                  colWidths=[82, TEXTO_ANCHO - 82])
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CREMA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (0, 0), 12), ("LEFTPADDING", (1, 0), (1, 0), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 12), ("TOPPADDING", (0, 0), (-1, -1), 9),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 10), ("LINEBEFORE", (0, 0), (0, 0), 2.4, color)]))
        self._bloque(t, antes=3, despues=11)

    def codigo(self, texto, archivo=None):
        lineas = textwrap.dedent(texto).strip("\n").split("\n")
        filas = [[XPreformatted(resaltar(linea) or " ", E["codigo"])] for linea in lineas]
        t = Tabla(filas, colWidths=[TEXTO_ANCHO], arriba=7, abajo=4)
        t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), CREMA_2), ("LINEBEFORE", (0, 0), (0, -1), 2.6, ACENTO),
                               ("LEFTPADDING", (0, 0), (-1, -1), 13), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                               ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, 0), 8), ("BOTTOMPADDING", (0, -1), (-1, -1), 8)]))
        if archivo:
            self.historia.append(Paragraph(escape(archivo), E["codigo_etq"]))
        self._bloque(t, despues=11)

    # --- tablas ---------------------------------------------------------------
    def tabla(self, encabezados, filas, anchos, derecha=(), mono=(), fuerte=(0,), tam=None):
        """Tabla de estilo editorial: solo reglas horizontales (gruesa arriba y abajo, fina en medio)."""
        def celda(valor, col, cab=False):
            if isinstance(valor, Flowable):
                return valor
            if cab:
                return Paragraph(md(str(valor).upper()), E["celda_cab_der" if col in derecha else "celda_cab"])
            estilo = ("celda_der" if col in derecha else "celda_mono" if col in mono
                      else "celda_fuerte" if col in fuerte else "celda")
            return Paragraph(md(str(valor)), E[estilo])

        datos = [[celda(v, i, True) for i, v in enumerate(encabezados)]]
        datos += [[celda(v, i) for i, v in enumerate(fila)] for fila in filas]
        t = Tabla(datos, colWidths=[a * TEXTO_ANCHO for a in anchos], repeatRows=1)
        estilo = [("LINEABOVE", (0, 0), (-1, 0), 1.3, TINTA), ("LINEBELOW", (0, 0), (-1, 0), 0.7, TINTA),
                  ("LINEBELOW", (0, -1), (-1, -1), 1.3, TINTA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                  ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                  ("TOPPADDING", (0, 0), (-1, -1), 4.6), ("BOTTOMPADDING", (0, 0), (-1, -1), 5.4),
                  ("TOPPADDING", (0, 0), (-1, 0), 6), ("BOTTOMPADDING", (0, 0), (-1, 0), 6)]
        if len(datos) > 2:
            estilo.append(("LINEBELOW", (0, 1), (-1, -2), 0.35, BORDE))
        t.setStyle(TableStyle(estilo))
        self._bloque(t, antes=2, despues=12)

    def definiciones(self, pares, ancho_termino=0.27):
        filas = [[Paragraph(md(a), E["termino"]), Paragraph(md(b), E["definicion"])] for a, b in pares]
        t = Tabla(filas, colWidths=[ancho_termino * TEXTO_ANCHO, (1 - ancho_termino) * TEXTO_ANCHO])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 6),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LINEBELOW", (0, 0), (-1, -2), 0.35, BORDE),
                               ("LINEABOVE", (0, 0), (-1, 0), 1.3, TINTA), ("LINEBELOW", (0, -1), (-1, -1), 1.3, TINTA)]))
        self._bloque(t, antes=2, despues=12)

    def cifras(self, pares):
        n = len(pares)
        t = Table([[Paragraph(md(v), E["cifra"]) for v, _ in pares], [Paragraph(md(e), E["cifra_etq"]) for _, e in pares]],
                  colWidths=[TEXTO_ANCHO / n] * n)
        t.setStyle(TableStyle([("LINEBEFORE", (1, 0), (-1, -1), 0.6, BORDE), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                               ("LEFTPADDING", (0, 0), (-1, -1), 12), ("LEFTPADDING", (0, 0), (0, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, 0), 1),
                               ("BOTTOMPADDING", (0, 1), (-1, 1), 2)]))
        self._bloque(t, antes=6, despues=14)

    # --- figuras --------------------------------------------------------------
    def _pie(self, texto):
        self.fig += 1
        return Paragraph(f'<font name="Sans-Bold" size="7.6" color="#c8553d">FIGURA {self.fig}</font>'
                         f'&nbsp;&nbsp;&nbsp;{md(texto)}', E["pie"])

    def _imagen(self, archivo, ancho, max_alto):
        ruta = self.capturas / archivo
        iw, ih = ImageReader(str(ruta)).getSize()
        w = ancho
        h = w * ih / iw
        if h > max_alto:
            h, w = max_alto, max_alto * iw / ih
        marco = Table([[Image(str(ruta), width=w, height=h)]], colWidths=[w + 1.6])
        marco.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.7, BORDE), ("LEFTPADDING", (0, 0), (-1, -1), 0.8),
                                   ("RIGHTPADDING", (0, 0), (-1, -1), 0.8), ("TOPPADDING", (0, 0), (-1, -1), 0.8),
                                   ("BOTTOMPADDING", (0, 0), (-1, -1), 0.8)]))
        marco.hAlign = "LEFT"
        return marco

    def _titulo_previo(self):
        """El título de sección que va justo antes de una figura viaja con ella."""
        if self.historia and isinstance(self.historia[-1], Titulo):
            return self.historia.pop()
        return None

    def _bloque(self, flowable, antes=0, despues=0):
        """Agrega un bloque; los títulos que lo preceden (sección, subtítulo, nombre de archivo) van con él."""
        cabezas = []
        while (self.historia and isinstance(self.historia[-1], Paragraph)
               and self.historia[-1].style.name in CABEZAS):
            cabezas.insert(0, self.historia.pop())
        if cabezas:
            self.historia.append(ConTitulo(cabezas, flowable, antes))
        else:
            self.historia += [Spacer(1, antes), flowable] if antes else [flowable]
        if despues:
            self.historia.append(Spacer(1, despues))

    def figura(self, archivo, pie, ancho=1.0, max_alto=470):
        ruta = self.capturas / archivo
        iw, ih = ImageReader(str(ruta)).getSize()
        w = TEXTO_ANCHO * ancho - 1.6
        h = w * ih / iw
        if h > max_alto:
            h, w = max_alto, max_alto * iw / ih
        titulo = self._titulo_previo()
        self.historia.append(Figura(ruta, self._pie(pie), w, h, titulo, marco=True, minimo=0.8))

    def figura_al_lado(self, archivo, pie, texto: list, ancho_imagen=180, max_alto=470):
        """Captura angosta (celular) a la izquierda y explicación a la derecha."""
        imagen = self._imagen(archivo, ancho_imagen, max_alto)
        derecha = []
        for t in texto:
            if isinstance(t, (list, tuple)):
                items = [ListItem(Paragraph(md(x), E["lista"]), leftIndent=13) for x in t]
                derecha.append(ListFlowable(items, bulletType="bullet", start="•", leftIndent=13, bulletColor=ACENTO,
                                            bulletFontName="Sans-Bold", bulletFontSize=9.4, spaceAfter=7))
            else:
                derecha.append(Paragraph(md(t), E["cuerpo"]))
        t = Table([[[imagen, self._pie(pie)], derecha]], colWidths=[ancho_imagen + 22, TEXTO_ANCHO - ancho_imagen - 22])
        t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("RIGHTPADDING", (0, 0), (0, 0), 22), ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
        self._bloque(t, antes=4, despues=10)

    def dibujo(self, dibujo, pie):
        titulo = self._titulo_previo()
        self.historia.append(Figura(dibujo, self._pie(pie), dibujo.width, dibujo.height, titulo, marco=False,
                                    minimo=0.85))

    def espacio(self, alto=8):
        self.historia.append(Spacer(1, alto))

    def salto(self):
        self.historia.append(PageBreak())

    # --- índice ---------------------------------------------------------------
    def indice(self, paginas: dict) -> list:
        piezas = [MarcaEncabezado("Contenido"), Paragraph("Contenido", E["indice_titulo"]),
                  Paragraph(md(self.datos["indice_nota"]), E["cap_intro"]), Spacer(1, 18)]
        grupos, actual = [], None
        for nivel, clave, numero, texto in self.entradas:
            if nivel == 0:
                actual = [(numero, texto, clave, [])]
                grupos.append(actual)
            else:
                actual[0][3].append((numero, texto, clave))
        for (numero, texto, clave, secciones), in grupos:
            filas = [[Paragraph(numero, E["indice_num"]), Paragraph(md(texto), E["indice_cap"]),
                      Paragraph(str(paginas.get(clave, "00")), E["indice_pag"])]]
            filas += [["", Paragraph(f'<font color="#c8553d">{n}</font>&nbsp;&nbsp;&nbsp;{md(t)}', E["indice_sec"]),
                       Paragraph(str(paginas.get(c, "00")), E["indice_pag_sec"])] for n, t, c in secciones]
            t = Table(filas, colWidths=[46, TEXTO_ANCHO - 46 - 40, 40])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, 0), "BOTTOM"), ("VALIGN", (0, 1), (-1, -1), "TOP"),
                                   ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 1.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 1.2),
                                   ("BOTTOMPADDING", (0, 0), (-1, 0), 5), ("BOTTOMPADDING", (0, -1), (-1, -1), 9),
                                   ("LINEBELOW", (0, -1), (-1, -1), 0.5, BORDE)]))
            piezas += [KeepTogether([t]), Spacer(1, 9)]
        return piezas

    def historia_completa(self, paginas: dict) -> list:
        historia = list(self.historia)
        while historia and isinstance(historia[-1], Spacer):    # un espacio final no debe abrir otra página
            historia.pop()
        return [Spacer(1, 1), NextPageTemplate("cuerpo"), PageBreak(), *self.indice(paginas), *historia]


# ---------------------------------------------------------------------------
# Documento: portada, encabezado, pie y registro de páginas para el índice
# ---------------------------------------------------------------------------
class Documento(BaseDocTemplate):
    def __init__(self, destino, manual: Manual):
        d = manual.datos
        super().__init__(destino, pagesize=letter, leftMargin=MARGEN_IZQ, rightMargin=MARGEN_DER,
                         topMargin=MARGEN_SUP, bottomMargin=MARGEN_INF, title=f"RRHH Micro · {d['titulo']}",
                         author="RRHH Micro · Práctica 22", subject=d["subtitulo"], creator="docs/generar_manuales.py")
        self.manual = manual
        self.paginas: dict = {}
        cuerpo = Frame(MARGEN_IZQ, MARGEN_INF, TEXTO_ANCHO, ALTO - MARGEN_SUP - MARGEN_INF, id="cuerpo",
                       leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        portada = Frame(0, 0, ANCHO, ALTO, id="portada", leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id="portada", frames=[portada], onPage=self._portada),
                               PageTemplate(id="cuerpo", frames=[cuerpo], onPageEnd=self._marco)])

    def afterFlowable(self, flowable):
        clave = getattr(flowable, "clave_indice", None)
        if clave and clave not in self.paginas:
            self.paginas[clave] = self.page

    # --- portada ----------------------------------------------------------------
    def _portada(self, c, _doc):
        d = self.manual.datos
        c.saveState()
        c.setFillColor(CREMA)
        c.rect(0, 0, ANCHO, ALTO, stroke=0, fill=1)
        # Motivo: el anillo de puntualidad del panel, grande y cortado por el borde
        cx, cy, r = ANCHO + 20, ALTO - 200, 170
        c.setLineWidth(40)
        c.setStrokeColor(PISTA)
        c.circle(cx, cy, r, stroke=1, fill=0)
        c.setStrokeColor(d["color"])
        c.arc(cx - r, cy - r, cx + r, cy + r, startAng=96, extent=212)
        c.setStrokeColor(d["color_2"])
        c.arc(cx - r, cy - r, cx + r, cy + r, startAng=308, extent=34)
        # Marca
        self._logo(c, MARGEN_IZQ, ALTO - 112)
        c.setFillColor(TINTA)
        c.setFont("Serif-Bold", 17)
        c.drawString(MARGEN_IZQ + 46, ALTO - 94, "RRHH Micro")
        c.setFillColor(SUAVE)
        c.setFont("Sans", 9)
        c.drawString(MARGEN_IZQ + 46, ALTO - 108, "Recursos humanos para microempresas")
        # Título
        y = 452
        texto = c.beginText(MARGEN_IZQ, y)
        texto.setFont("Sans-Bold", 9.6)
        texto.setFillColor(d["color_2"])
        texto.setCharSpace(2.4)
        texto.textOut(d["antetitulo"])
        texto.setCharSpace(0)
        c.drawText(texto)
        c.setFillColor(TINTA)
        c.setFont("Serif-Bold", 46)
        c.drawString(MARGEN_IZQ - 2, y - 56, d["titulo"])
        c.setFillColor(TINTA_2)
        c.setFont("Serif-Italic", 15.5)
        for i, linea in enumerate(d["subtitulo_lineas"]):
            c.drawString(MARGEN_IZQ, y - 90 - i * 21, linea)
        c.setStrokeColor(ACENTO)
        c.setLineWidth(3)
        c.line(MARGEN_IZQ, y - 112 - (len(d["subtitulo_lineas"]) - 1) * 21, MARGEN_IZQ + 56,
               y - 112 - (len(d["subtitulo_lineas"]) - 1) * 21)
        # Cifras
        y = 232
        c.setStrokeColor(BORDE)
        c.setLineWidth(0.8)
        c.line(MARGEN_IZQ, y + 34, ANCHO - MARGEN_DER, y + 34)
        ancho = TEXTO_ANCHO / len(d["cifras"])
        for i, (valor, etiqueta) in enumerate(d["cifras"]):
            x = MARGEN_IZQ + i * ancho
            if i:
                c.line(x - 12, y - 30, x - 12, y + 18)
            c.setFillColor(TINTA)
            c.setFont("Sans-Bold", 22)
            c.drawString(x, y - 2, valor)
            c.setFillColor(SUAVE)
            c.setFont("Sans", 8.6)
            for j, linea in enumerate(etiqueta.split("\n")):
                c.drawString(x, y - 18 - j * 11, linea)
        # Banda inferior
        c.setFillColor(d["banda"])
        c.rect(0, 0, ANCHO, 118, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Serif-Bold", 12.5)
        c.drawString(MARGEN_IZQ, 70, "Práctica 22 · RRHH Micro")
        c.setFont("Sans", 9)
        c.setFillColor(colors.Color(1, 1, 1, alpha=0.78))
        c.drawString(MARGEN_IZQ, 53, "Fundamentos de Inteligencia Artificial · Unidad 1")
        c.drawString(MARGEN_IZQ, 39, "Flask · MongoDB Atlas · Python")
        c.setFillColor(colors.white)
        c.setFont("Sans-Bold", 9.4)
        c.drawRightString(ANCHO - MARGEN_DER, 70, f"Versión {d['version']}")
        c.setFont("Sans", 9)
        c.setFillColor(colors.Color(1, 1, 1, alpha=0.78))
        c.drawRightString(ANCHO - MARGEN_DER, 53, d["fecha"])
        c.drawRightString(ANCHO - MARGEN_DER, 39, d["paginas_texto"])
        c.restoreState()

    @staticmethod
    def _logo(c, x, y):
        """El ícono de la aplicación: dos personas sobre un cuadro terracota."""
        c.setFillColor(ACENTO)
        c.roundRect(x, y, 36, 36, 9, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.circle(x + 14, y + 23, 4.6, stroke=0, fill=1)
        c.wedge(x + 5.5, y + 6, x + 22.5, y + 23, 0, 180, stroke=0, fill=1)
        c.setFillColor(colors.Color(1, 1, 1, alpha=0.82))
        c.circle(x + 24.5, y + 21.5, 3.6, stroke=0, fill=1)
        c.wedge(x + 18.5, y + 7.5, x + 31.5, y + 20.5, 0, 180, stroke=0, fill=1)

    # --- encabezado y pie -------------------------------------------------------
    def _marco(self, c, _doc):
        n = c.getPageNumber()
        c.saveState()
        if getattr(c, "_rrhh_apertura", None) == n:
            c.setFillColor(self.manual.datos["banda"])
            c.rect(0, ALTO - 262, 10, 262, stroke=0, fill=1)
        else:
            y = ALTO - 50
            c.setFillColor(TINTA)
            c.setFont("Serif-Bold", 9.2)
            c.drawString(MARGEN_IZQ, y, "RRHH Micro")
            ancho = stringWidth("RRHH Micro", "Serif-Bold", 9.2)
            c.setFillColor(SUAVE)
            c.setFont("Sans", 8.4)
            c.drawString(MARGEN_IZQ + ancho + 6, y, f"·  {self.manual.datos['titulo']}")
            capitulo = getattr(c, "_rrhh_capitulo", "")
            if capitulo:
                c.drawRightString(ANCHO - MARGEN_DER, y, capitulo)
            c.setStrokeColor(BORDE)
            c.setLineWidth(0.6)
            c.line(MARGEN_IZQ, y - 10, ANCHO - MARGEN_DER, y - 10)
        c.setFillColor(SUAVE)
        c.setFont("Sans", 7.8)
        c.drawString(MARGEN_IZQ, 40, "Práctica 22 · Fundamentos de Inteligencia Artificial")
        texto = str(n)
        ancho = stringWidth(texto, "Sans-Bold", 8.4) + 16
        x = ANCHO - MARGEN_DER - ancho
        c.setFillColor(self.manual.datos["banda"])
        c.roundRect(x, 35, ancho, 16, 8, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont("Sans-Bold", 8.4)
        c.drawCentredString(x + ancho / 2, 40, texto)
        c.restoreState()


def generar(destino: Path, construir, ctx: dict, datos: dict, capturas: Path) -> int:
    """Dos pasadas: la primera averigua en qué página cae cada título; la segunda escribe el índice."""
    paginas: dict = {}
    total = 0
    for paso in (1, 2):
        manual = Manual({**datos, "paginas_texto": datos.get("paginas_texto", "")}, capturas)
        construir(manual, ctx)
        doc = Documento(io.BytesIO() if paso == 1 else str(destino), manual)
        doc.build(manual.historia_completa(paginas))
        paginas, total = doc.paginas, doc.page
        datos = {**datos, "paginas_texto": f"{total} páginas"}
    return total
