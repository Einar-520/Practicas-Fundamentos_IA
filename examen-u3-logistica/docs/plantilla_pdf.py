"""Plantilla común de los manuales en PDF (reportlab).

Define la portada, el índice con enlaces, los encabezados y pies con
«Página n de N», los estilos de texto y los bloques reutilizables: tablas,
figuras numeradas, notas, código y diagramas.
"""
from __future__ import annotations

from pathlib import Path
from xml.sax.saxutils import escape

import matplotlib
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame, Image, KeepTogether,
                                ListFlowable, ListItem, NextPageTemplate, PageBreak, PageTemplate, Paragraph,
                                Preformatted, Spacer, Table, TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

# ---------------------------------------------------------------------------
# Fuentes (DejaVu viene con matplotlib y tiene todos los acentos)
# ---------------------------------------------------------------------------
_TTF = Path(matplotlib.get_data_path()) / "fonts" / "ttf"
for nombre, archivo in {"Sans": "DejaVuSans.ttf", "Sans-Bold": "DejaVuSans-Bold.ttf",
                        "Sans-Italic": "DejaVuSans-Oblique.ttf", "Sans-BoldItalic": "DejaVuSans-BoldOblique.ttf",
                        "Mono": "DejaVuSansMono.ttf", "Mono-Bold": "DejaVuSansMono-Bold.ttf"}.items():
    pdfmetrics.registerFont(TTFont(nombre, str(_TTF / archivo)))
pdfmetrics.registerFontFamily("Sans", normal="Sans", bold="Sans-Bold", italic="Sans-Italic", boldItalic="Sans-BoldItalic")
pdfmetrics.registerFontFamily("Mono", normal="Mono", bold="Mono-Bold", italic="Mono", boldItalic="Mono-Bold")

# ---------------------------------------------------------------------------
# Paleta (la misma de la interfaz web y de las gráficas)
# ---------------------------------------------------------------------------
TINTA = colors.HexColor("#16302b")
TINTA_2 = colors.HexColor("#234740")
TEXTO = colors.HexColor("#1f2b28")
SUAVE = colors.HexColor("#5f6f6a")
BORDE = colors.HexColor("#ddd8cc")
FONDO = colors.HexColor("#f6f4ee")
VERDE = colors.HexColor("#1f7a5f")
VERDE_CLARO = colors.HexColor("#e2f1ea")
MENTA = colors.HexColor("#9fe0c7")
AMBAR = colors.HexColor("#d68a1f")
AMBAR_CLARO = colors.HexColor("#fbefd9")
ROJO = colors.HexColor("#b03c40")
ROJO_CLARO = colors.HexColor("#f8e2e2")
AZUL = colors.HexColor("#33619e")
AZUL_CLARO = colors.HexColor("#e3ebf6")
MORADO = colors.HexColor("#7b59b6")
BLANCO = colors.white

PAGINA = letter
MARGEN_X = 2.2 * cm
ANCHO_UTIL = PAGINA[0] - 2 * MARGEN_X

# ---------------------------------------------------------------------------
# Estilos de párrafo
# ---------------------------------------------------------------------------
def _estilo(nombre, **kw):
    base = {"fontName": "Sans", "fontSize": 9.6, "leading": 14.6, "textColor": TEXTO, "spaceAfter": 6}
    base.update(kw)
    return ParagraphStyle(nombre, **base)


E = {
    "cuerpo": _estilo("cuerpo"),
    "destacado": _estilo("destacado", fontSize=10.6, leading=16, textColor=TINTA_2, spaceAfter=10),
    "h2": _estilo("h2", fontName="Sans-Bold", fontSize=13, leading=17, textColor=TINTA, spaceBefore=12, spaceAfter=6,
                  keepWithNext=1),
    "h3": _estilo("h3", fontName="Sans-Bold", fontSize=10.4, leading=14, textColor=VERDE, spaceBefore=8, spaceAfter=4,
                  keepWithNext=1),
    "celda": _estilo("celda", fontSize=8.3, leading=11, spaceAfter=0),
    "celda_num": _estilo("celda_num", fontSize=8.3, leading=11, spaceAfter=0, alignment=2),
    "celda_cab": _estilo("celda_cab", fontName="Sans-Bold", fontSize=8, leading=10.5, textColor=BLANCO, spaceAfter=0),
    "pie": _estilo("pie", fontName="Sans-Italic", fontSize=8.2, leading=11, textColor=SUAVE, alignment=TA_CENTER,
                   spaceBefore=4, spaceAfter=12),
    "nota": _estilo("nota", fontSize=8.9, leading=13, spaceAfter=0),
    "codigo": _estilo("codigo", fontName="Mono", fontSize=7.6, leading=10.4, textColor=TINTA, spaceAfter=0),
    "vineta": _estilo("vineta", spaceAfter=3),
    "indice_titulo": _estilo("indice_titulo", fontName="Sans-Bold", fontSize=24, leading=30, textColor=TINTA, spaceAfter=4),
    "indice_sub": _estilo("indice_sub", fontSize=9.5, textColor=SUAVE, spaceAfter=18),
}
TOC_NIVELES = [
    ParagraphStyle("toc0", fontName="Sans-Bold", fontSize=10.4, leading=14, textColor=TINTA, spaceBefore=5,
                   leftIndent=0, firstLineIndent=0),
    ParagraphStyle("toc1", fontName="Sans", fontSize=9.2, leading=12.4, textColor=TEXTO, leftIndent=18,
                   firstLineIndent=0),
]


def C(texto: str) -> str:
    """Código en línea."""
    return f'<font name="Mono" size="8.6" color="#1f5a48">{escape(str(texto))}</font>'


def num(valor, cifras=0) -> str:
    return f"{valor:,.{cifras}f}"


def pct(valor, cifras=2) -> str:
    return f"{valor * 100:.{cifras}f} %"


# ---------------------------------------------------------------------------
# Flowables propios
# ---------------------------------------------------------------------------
class Capitulo(Flowable):
    """Encabezado de capítulo: número grande, título y línea de acento."""

    def __init__(self, numero: int, titulo: str, resumen: str = ""):
        super().__init__()
        self.numero, self.titulo, self.resumen = numero, titulo, resumen
        self.texto_toc = f"{numero}. {titulo}"

    def wrap(self, ancho, alto):
        self.ancho = ancho
        self._resumen = Paragraph(self.resumen, E["destacado"]) if self.resumen else None
        alto_resumen = self._resumen.wrap(ancho, alto)[1] + 6 if self._resumen else 0
        self.alto = 78 + alto_resumen
        return ancho, self.alto

    def draw(self):
        c = self.canv
        y = self.alto
        c.setFillColor(VERDE)
        c.setFont("Sans-Bold", 9)
        c.drawString(0, y - 12, f"CAPÍTULO {self.numero}")
        c.setFillColor(TINTA)
        c.setFont("Sans-Bold", 21)
        c.drawString(0, y - 40, self.titulo)
        c.setStrokeColor(VERDE)
        c.setLineWidth(3)
        c.line(0, y - 54, 46, y - 54)
        c.setStrokeColor(BORDE)
        c.setLineWidth(0.8)
        c.line(50, y - 54, self.ancho, y - 54)
        if self._resumen:
            self._resumen.drawOn(c, 0, y - 66 - self._resumen.height)


class Seccion(Paragraph):
    """Subtítulo que aparece en el índice."""

    def __init__(self, texto: str):
        super().__init__(texto, E["h2"])
        self.texto_toc = texto


# ---------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------
class LienzoNumerado(canvas.Canvas):
    """Dibuja «Página n de N» cuando ya se conoce el total de páginas."""
    pie_izquierdo = ""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._paginas = []

    def showPage(self):
        self._paginas.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._paginas)
        for estado in self._paginas:
            self.__dict__.update(estado)
            if self._pageNumber > 1:
                self._pie(total)
            super().showPage()
        super().save()

    def _pie(self, total):
        ancho, _ = PAGINA
        self.setStrokeColor(BORDE)
        self.setLineWidth(0.6)
        self.line(MARGEN_X, 1.55 * cm, ancho - MARGEN_X, 1.55 * cm)
        self.setFont("Sans", 7.6)
        self.setFillColor(SUAVE)
        self.drawString(MARGEN_X, 1.05 * cm, self.pie_izquierdo)
        self.setFont("Sans-Bold", 7.8)
        self.setFillColor(TINTA)
        self.drawRightString(ancho - MARGEN_X, 1.05 * cm, f"Página {self._pageNumber} de {total}")


class Manual(BaseDocTemplate):
    def __init__(self, ruta: Path, portada: dict):
        super().__init__(str(ruta), pagesize=PAGINA, leftMargin=MARGEN_X, rightMargin=MARGEN_X,
                         topMargin=2.5 * cm, bottomMargin=2.3 * cm, title=f"{portada['titulo']} · {portada['sistema']}",
                         author=portada.get("autor", ""), subject=portada["descripcion"],
                         creator="docs/generar_manuales.py (reportlab)")
        self.portada = portada
        self.seccion = "Índice"
        self._claves = 0
        normal = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id="normal")
        completa = Frame(0, 0, PAGINA[0], PAGINA[1], id="portada", leftPadding=0, rightPadding=0,
                         topPadding=0, bottomPadding=0)
        self.addPageTemplates([
            PageTemplate("portada", [completa], onPage=self._dibujar_portada),
            PageTemplate("contenido", [normal], onPageEnd=self._dibujar_encabezado),
        ])

    def beforeDocument(self):
        # multiBuild repite la construcción hasta que el índice no cambia: las claves deben ser iguales en cada pasada
        self._claves = 0
        self.seccion = "Índice"

    def afterFlowable(self, flowable):
        if isinstance(flowable, Capitulo):
            nivel = 0
            self.seccion = flowable.texto_toc
        elif isinstance(flowable, Seccion):
            nivel = 1
        else:
            return
        self._claves += 1
        clave = f"seccion-{self._claves}"
        self.canv.bookmarkPage(clave)
        self.canv.addOutlineEntry(flowable.texto_toc, clave, level=nivel, closed=nivel > 0)
        self.notify("TOCEntry", (nivel, flowable.texto_toc, self.page, clave))

    # --- Encabezado de las páginas de contenido ---
    def _dibujar_encabezado(self, c, doc):
        ancho, alto = PAGINA
        c.saveState()
        c.setFillColor(VERDE)
        c.roundRect(MARGEN_X, alto - 1.62 * cm, 10, 10, 2.5, stroke=0, fill=1)
        c.setFont("Sans-Bold", 7.8)
        c.setFillColor(TINTA)
        c.drawString(MARGEN_X + 15, alto - 1.55 * cm, f"{self.portada['marca']} · {self.portada['titulo']}")
        c.setFont("Sans", 7.8)
        c.setFillColor(SUAVE)
        c.drawRightString(ancho - MARGEN_X, alto - 1.55 * cm, self.seccion)
        c.setStrokeColor(BORDE)
        c.setLineWidth(0.6)
        c.line(MARGEN_X, alto - 1.85 * cm, ancho - MARGEN_X, alto - 1.85 * cm)
        c.restoreState()

    # --- Portada ---
    def _dibujar_portada(self, c, doc):
        p = self.portada
        ancho, alto = PAGINA
        c.saveState()
        c.setFillColor(TINTA)
        c.rect(0, 0, ancho, alto, stroke=0, fill=1)
        # Formas decorativas: rutas y nodos de una red de distribución
        c.setFillColor(colors.HexColor("#1d4a3f"))
        c.circle(ancho + 40, alto - 120, 260, stroke=0, fill=1)
        c.setFillColor(colors.HexColor("#21574a"))
        c.circle(ancho - 30, alto - 170, 150, stroke=0, fill=1)
        c.setStrokeColor(colors.HexColor("#3c7d6b"))
        c.setLineWidth(1.2)
        # La red ocupa el espacio libre entre la descripción y la ficha, sin cruzar los títulos
        bx, by = ancho - 300, 4.3 * cm + 18
        nodos = [(bx + 50, by + 150), (bx + 150, by + 215), (bx + 230, by + 120),
                 (bx + 110, by + 62), (bx + 205, by), (bx, by + 10)]
        for a, b in [(0, 1), (1, 2), (0, 3), (3, 2), (3, 4), (3, 5), (5, 0), (2, 4)]:
            c.line(*nodos[a], *nodos[b])
        for i, (x, y) in enumerate(nodos):
            c.setFillColor(AMBAR if i in (1, 4) else MENTA)
            c.circle(x, y, 5.5 if i in (1, 4) else 4, stroke=0, fill=1)
        # Logotipo
        x0, y0, lado = MARGEN_X, alto - 3.6 * cm, 46
        c.setFillColor(VERDE)
        c.roundRect(x0, y0, lado, lado, 11, stroke=0, fill=1)
        c.setStrokeColor(BLANCO)
        c.setLineWidth(2.4)
        e = lado / 64.0
        caja = [(14, 40.5), (32, 50), (50, 40.5), (50, 23.5), (32, 14), (14, 23.5)]
        puntos = [(x0 + x * e, y0 + (64 - y) * e) for x, y in caja]
        camino = c.beginPath()
        camino.moveTo(*puntos[0])
        for punto in puntos[1:]:
            camino.lineTo(*punto)
        camino.close()
        c.drawPath(camino, stroke=1, fill=0)
        c.line(x0 + 14 * e, y0 + 40.5 * e, x0 + 32 * e, y0 + 31 * e)
        c.line(x0 + 50 * e, y0 + 40.5 * e, x0 + 32 * e, y0 + 31 * e)
        c.line(x0 + 32 * e, y0 + 31 * e, x0 + 32 * e, y0 + 14 * e)
        c.setFillColor(colors.HexColor("#f2b45a"))
        c.circle(x0 + 23 * e, y0 + 45.2 * e, 3 * e, stroke=0, fill=1)
        c.circle(x0 + 41 * e, y0 + 45.2 * e, 3 * e, stroke=0, fill=1)
        c.setFillColor(BLANCO)
        c.setFont("Sans-Bold", 15)
        c.drawString(x0 + lado + 12, y0 + 26, p["marca"])
        c.setFillColor(colors.HexColor("#9fbab2"))
        c.setFont("Sans", 9)
        c.drawString(x0 + lado + 12, y0 + 11, p["empresa"])
        # Títulos
        y = alto * 0.56
        c.setFillColor(MENTA)
        c.setFont("Sans-Bold", 9.5)
        c.drawString(MARGEN_X, y + 74, p["antetitulo"].upper())
        c.setFillColor(BLANCO)
        c.setFont("Sans-Bold", 38)
        c.drawString(MARGEN_X, y + 28, p["titulo"])
        c.setFillColor(colors.HexColor("#cfe5dd"))
        c.setFont("Sans", 17)
        c.drawString(MARGEN_X, y, p["sistema"])
        c.setStrokeColor(AMBAR)
        c.setLineWidth(3)
        c.line(MARGEN_X, y - 20, MARGEN_X + 60, y - 20)
        descripcion = Paragraph(p["descripcion"], ParagraphStyle(
            "portada_desc", fontName="Sans", fontSize=10.5, leading=16, textColor=colors.HexColor("#c6dbd4")))
        _, alto_desc = descripcion.wrap(ancho * 0.58, 200)
        descripcion.drawOn(c, MARGEN_X, y - 34 - alto_desc)
        # Ficha inferior
        c.setFillColor(colors.HexColor("#10241f"))
        c.rect(0, 0, ancho, 4.3 * cm, stroke=0, fill=1)
        datos = p["ficha"]
        columna = (ancho - 2 * MARGEN_X) / len(datos)
        for i, (etiqueta, valor) in enumerate(datos):
            x = MARGEN_X + i * columna
            c.setFillColor(colors.HexColor("#87a69d"))
            c.setFont("Sans-Bold", 7.2)
            c.drawString(x, 2.75 * cm, etiqueta.upper())
            c.setFillColor(BLANCO)
            c.setFont("Sans", 9.4)
            for j, linea in enumerate(valor.split("\n")):
                c.drawString(x, 2.15 * cm - j * 13, linea)
        c.restoreState()

    def construir(self, contenido: list):
        LienzoNumerado.pie_izquierdo = f"{self.portada['empresa']} · {self.portada['sistema']}"
        indice = TableOfContents()
        indice.levelStyles = TOC_NIVELES
        indice.dotsMinLevel = 0
        historia = [Spacer(1, 1), NextPageTemplate("contenido"), PageBreak(),
                    Paragraph("Índice", E["indice_titulo"]),
                    Paragraph("Haz clic en un título para ir a su página.", E["indice_sub"]),
                    indice, *_unir_titulos(contenido)]   # cada capítulo empieza con su propio salto de página
        self.multiBuild(historia, canvasmaker=LienzoNumerado)


def _unir_titulos(historia: list) -> list:
    """Mete en el KeepTogether siguiente los títulos que lo preceden.

    keepWithNext de reportlab no agrupa un título con un KeepTogether (figuras, código y tablas
    cortas), así que el título podía quedar solo al pie de una página.
    """
    salida = []
    for flowable in historia:
        if isinstance(flowable, KeepTogether):
            titulos = []
            while salida and not isinstance(salida[-1], KeepTogether) and salida[-1].getKeepWithNext():
                titulos.insert(0, salida.pop())
            if titulos:
                flowable = KeepTogether(titulos + list(flowable._content))
        salida.append(flowable)
    return salida


# ---------------------------------------------------------------------------
# Bloques de contenido
# ---------------------------------------------------------------------------
class Contador:
    figuras = 0
    tablas = 0

    @classmethod
    def reiniciar(cls):
        cls.figuras = cls.tablas = 0


def P(texto: str, estilo: str = "cuerpo") -> Paragraph:
    return Paragraph(texto, E[estilo])


def capitulo(numero: int, titulo: str, resumen: str = "", nueva_pagina: bool = True) -> list:
    return ([PageBreak()] if nueva_pagina else [CondPageBreak(9 * cm)]) + [Capitulo(numero, titulo, resumen)]


def seccion(texto: str) -> list:
    return [CondPageBreak(3.2 * cm), Seccion(texto)]


def subseccion(texto: str) -> Paragraph:
    return P(texto, "h3")


def vinetas(elementos: list[str], numeradas: bool = False) -> ListFlowable:
    items = [ListItem(P(t, "vineta"), leftIndent=14) for t in elementos]
    if numeradas:
        return ListFlowable(items, bulletType="1", bulletFontName="Sans-Bold", bulletFontSize=9,
                            bulletColor=VERDE, leftIndent=16, spaceAfter=6)
    return ListFlowable(items, bulletType="bullet", start="•", bulletFontName="Sans", bulletFontSize=10,
                        bulletColor=VERDE, leftIndent=14, spaceAfter=6)


def tabla(cabeceras: list[str], filas: list[list], anchos: list[float] | None = None,
          numericas: tuple[int, ...] = (), titulo: str = "", resaltar_ultima: bool = False) -> list:
    """Tabla con encabezado oscuro y filas alternadas. Los anchos son fracciones del ancho útil."""
    datos = [[Paragraph(h, E["celda_cab"]) for h in cabeceras]]
    for fila in filas:
        datos.append([c if isinstance(c, Flowable) else
                      Paragraph(str(c), E["celda_num" if i in numericas else "celda"]) for i, c in enumerate(fila)])
    anchos_pt = [a * ANCHO_UTIL for a in anchos] if anchos else None
    t = Table(datos, colWidths=anchos_pt, repeatRows=1, hAlign="LEFT")
    estilo = [
        ("BACKGROUND", (0, 0), (-1, 0), TINTA),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 6), ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 1), (-1, -1), 0.4, BORDE),
        ("BOX", (0, 0), (-1, -1), 0.6, BORDE),
    ]
    for i in range(1, len(datos)):
        if i % 2 == 0:
            estilo.append(("BACKGROUND", (0, i), (-1, i), FONDO))
    if resaltar_ultima:
        estilo += [("BACKGROUND", (0, -1), (-1, -1), VERDE_CLARO), ("LINEABOVE", (0, -1), (-1, -1), 0.8, VERDE)]
    t.setStyle(TableStyle(estilo))
    bloque = [t]
    if titulo:
        Contador.tablas += 1
        bloque.append(P(f"Tabla {Contador.tablas}. {titulo}", "pie"))
    else:
        bloque.append(Spacer(1, 8))
    # Las tablas cortas no se parten entre páginas (y su pie se queda con ellas)
    return [KeepTogether(bloque)] if len(filas) <= 14 else bloque


def figura(ruta: Path, pie: str, ancho: float = 1.0, alto_max: float = 15.5 * cm, borde: bool = True) -> KeepTogether:
    """Imagen escalada al ancho indicado (fracción del ancho útil) con pie numerado."""
    ruta = Path(ruta)
    if not ruta.exists():
        return KeepTogether([nota(f"Falta la imagen <b>{escape(ruta.name)}</b>: ejecuta la actividad correspondiente "
                                  "y vuelve a generar los manuales.", "aviso")])
    w, h = ImageReader(str(ruta)).getSize()
    ancho_pt = ANCHO_UTIL * ancho - (14 if borde else 0)
    alto_pt = ancho_pt * h / w
    if alto_pt > alto_max:
        ancho_pt, alto_pt = alto_max * w / h, alto_max
    imagen = Image(str(ruta), width=ancho_pt, height=alto_pt)
    marco = Table([[imagen]], hAlign="CENTER")
    marco.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, BORDE if borde else BLANCO),
                               ("BACKGROUND", (0, 0), (-1, -1), BLANCO),
                               ("TOPPADDING", (0, 0), (-1, -1), 6 if borde else 0),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 6 if borde else 0),
                               ("LEFTPADDING", (0, 0), (-1, -1), 6 if borde else 0),
                               ("RIGHTPADDING", (0, 0), (-1, -1), 6 if borde else 0)]))
    Contador.figuras += 1
    return KeepTogether([Spacer(1, 4), marco, P(f"Figura {Contador.figuras}. {pie}", "pie")])


def nota(texto: str, tipo: str = "info") -> Table:
    tonos = {"info": (AZUL_CLARO, AZUL, "Nota"), "aviso": (AMBAR_CLARO, AMBAR, "Importante"),
             "consejo": (VERDE_CLARO, VERDE, "Consejo"), "error": (ROJO_CLARO, ROJO, "Atención")}
    fondo, acento, etiqueta = tonos[tipo]
    contenido = P(f'<font name="Sans-Bold" color="{acento.hexval().replace("0x", "#")}">{etiqueta}.</font> {texto}', "nota")
    t = Table([[contenido]], colWidths=[ANCHO_UTIL], hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), fondo), ("LINEBEFORE", (0, 0), (0, -1), 3, acento),
                           ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 10)]))
    t.spaceAfter = 9
    t.spaceBefore = 3
    return t


def _envolver(texto: str, maximo: int) -> str:
    """Parte las líneas largas en un espacio o coma; la continuación lleva 4 espacios más de sangría."""
    salida = []
    for linea in texto.split("\n"):
        sangria = len(linea) - len(linea.lstrip(" "))
        while len(linea) > maximo:
            corte = linea.rfind(" ", sangria + 10, maximo)            # primero en un espacio
            if corte <= sangria:
                corte = linea.rfind(",", sangria + 10, maximo)        # luego en una coma
            if corte <= sangria:
                corte = maximo - 1
            salida.append(linea[:corte + 1].rstrip())
            linea = " " * (sangria + 4) + linea[corte + 1:].lstrip()
        salida.append(linea)
    return "\n".join(salida)


def codigo(texto: str, titulo: str = "") -> KeepTogether:
    estilo = ParagraphStyle("codigo_oscuro", parent=E["codigo"], textColor=colors.HexColor("#d7e7e1"))
    maximo = int((ANCHO_UTIL - 24) / pdfmetrics.stringWidth("M", estilo.fontName, estilo.fontSize))
    filas = []
    if titulo:
        filas.append([Paragraph(f'<font name="Sans-Bold" size="7.4" color="#9fbab2">{escape(titulo)}</font>', E["celda"])])
    filas.append([Preformatted(_envolver(texto.strip("\n"), maximo), estilo)])
    t = Table(filas, colWidths=[ANCHO_UTIL], hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#10241f")),
                           ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                           ("LEFTPADDING", (0, 0), (-1, -1), 11), ("RIGHTPADDING", (0, 0), (-1, -1), 10)]))
    t.spaceAfter = 10
    t.spaceBefore = 2
    return KeepTogether([t])   # el título nunca queda separado del código


def tarjetas(cifras: list[tuple[str, str, str]]) -> Table:
    """Fila de indicadores (etiqueta, valor, nota) como en el panel web."""
    celdas = []
    for etiqueta, valor, detalle in cifras:
        celdas.append([P(f'<font size="7.4" color="#5f6f6a">{etiqueta}</font>', "celda"),
                       P(f'<para leading="17"><font name="Sans-Bold" size="13.5" color="#16302b">{valor}</font></para>',
                         "celda"),
                       P(f'<font size="7" color="#5f6f6a">{detalle}</font>', "celda")])
    columnas = [Table([[fila] for fila in celda], colWidths=[ANCHO_UTIL / len(cifras) - 8]) for celda in celdas]
    for t in columnas:
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    fila = Table([columnas], colWidths=[ANCHO_UTIL / len(cifras)] * len(cifras), hAlign="LEFT")
    estilo = [("BOX", (i, 0), (i, 0), 0.6, BORDE) for i in range(len(cifras))]
    estilo += [("LINEBEFORE", (i, 0), (i, 0), 3, [VERDE, AMBAR, AZUL, MORADO, VERDE, AMBAR][i % 6]) for i in range(len(cifras))]
    estilo += [("BACKGROUND", (0, 0), (-1, -1), BLANCO), ("TOPPADDING", (0, 0), (-1, -1), 7),
               ("BOTTOMPADDING", (0, 0), (-1, -1), 7), ("LEFTPADDING", (0, 0), (-1, -1), 9)]
    fila.setStyle(TableStyle(estilo))
    fila.spaceAfter = 12
    fila.spaceBefore = 4
    return fila


# ---------------------------------------------------------------------------
# Diagramas vectoriales
# ---------------------------------------------------------------------------
def _caja(d, x, y, w, h, texto, fondo=BLANCO, borde=BORDE, color=TINTA, fuente="Sans-Bold", tamano=7.6, radio=5):
    d.add(Rect(x, y, w, h, rx=radio, ry=radio, fillColor=fondo, strokeColor=borde, strokeWidth=0.8))
    lineas = texto.split("\n")
    alto_linea = tamano + 2.2
    inicio = y + h / 2 + (len(lineas) - 1) * alto_linea / 2 - tamano * 0.35
    for i, linea in enumerate(lineas):
        d.add(String(x + w / 2, inicio - i * alto_linea, linea, fontName=fuente, fontSize=tamano,
                     fillColor=color, textAnchor="middle"))


def _flecha(d, x1, y1, x2, y2, color=SUAVE, ancho=1.0, punta=5):
    d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=ancho))
    import math
    angulo = math.atan2(y2 - y1, x2 - x1)
    a1, a2 = angulo + math.radians(152), angulo - math.radians(152)
    d.add(Polygon([x2, y2, x2 + punta * math.cos(a1), y2 + punta * math.sin(a1),
                   x2 + punta * math.cos(a2), y2 + punta * math.sin(a2)], fillColor=color, strokeColor=color, strokeWidth=0.5))


def diagrama_capas(capas: list[tuple[str, list[str], colors.Color, str]]) -> Drawing:
    """Bandas horizontales: nombre de la capa y sus módulos."""
    alto_banda, separacion = 40, 8
    alto = len(capas) * (alto_banda + separacion)
    d = Drawing(ANCHO_UTIL, alto)
    for i, (nombre, modulos, color, nota_capa) in enumerate(capas):
        y = alto - (i + 1) * (alto_banda + separacion) + separacion / 2
        d.add(Rect(0, y, ANCHO_UTIL, alto_banda, rx=6, ry=6, fillColor=FONDO, strokeColor=BORDE, strokeWidth=0.7))
        d.add(Rect(0, y, 5, alto_banda, fillColor=color, strokeColor=color))
        d.add(String(14, y + alto_banda / 2 + 2, nombre, fontName="Sans-Bold", fontSize=8.6, fillColor=TINTA))
        d.add(String(14, y + alto_banda / 2 - 9, nota_capa, fontName="Sans", fontSize=6.6, fillColor=SUAVE))
        x, relleno, hueco = 118, 10, 5
        disponible = ANCHO_UTIL - x - 6
        tam = 7.0   # se reduce hasta que todos los módulos de la capa quepan en una fila
        while tam > 5 and sum(pdfmetrics.stringWidth(m, "Mono", tam) + relleno for m in modulos) \
                + hueco * (len(modulos) - 1) > disponible:
            tam -= 0.1
        for modulo in modulos:
            w = pdfmetrics.stringWidth(modulo, "Mono", tam) + relleno
            d.add(Rect(x, y + 11, w, 18, rx=4, ry=4, fillColor=BLANCO, strokeColor=BORDE, strokeWidth=0.7))
            d.add(String(x + relleno / 2, y + 17, modulo, fontName="Mono", fontSize=tam, fillColor=TINTA))
            x += w + hueco
    return d


def diagrama_flujo(actividades: list[tuple[str, list[str]]]) -> Drawing:
    """Las cinco actividades en orden, lo que produce cada una y quién lo consume."""
    ancho, alto = ANCHO_UTIL, 262
    d = Drawing(ancho, alto)
    n = len(actividades)
    sep = 12
    w = (ancho - (n - 1) * sep) / n
    y_caja, h_caja = 178, 40
    d.add(String(0, alto - 10, "pipeline.ejecutar_todo()", fontName="Mono-Bold", fontSize=7.6, fillColor=VERDE))
    entradas = {0: "semilla 42 · N envíos", 3: "MNIST (60,000 + 10,000)"}
    for i, (titulo, productos) in enumerate(actividades):
        x = i * (w + sep)
        _caja(d, x, y_caja, w, h_caja, titulo, fondo=VERDE if i < 4 else TINTA, borde=VERDE if i < 4 else TINTA,
              color=BLANCO, tamano=7.4)
        if i < n - 1:
            _flecha(d, x + w + 1, y_caja + h_caja / 2, x + w + sep - 1, y_caja + h_caja / 2, VERDE, 1.2)
        if i in entradas:
            d.add(String(x + w / 2, y_caja + h_caja + 16, entradas[i], fontName="Sans", fontSize=6.4,
                         fillColor=SUAVE, textAnchor="middle"))
            _flecha(d, x + w / 2, y_caja + h_caja + 12, x + w / 2, y_caja + h_caja + 2, SUAVE, 0.8, 4)
        for j, producto in enumerate(productos):
            d.add(String(x + 3, y_caja - 13 - j * 10, producto, fontName="Mono", fontSize=5.9, fillColor=TINTA))
        _flecha(d, x + w / 2, y_caja - 15 - len(productos) * 10, x + w / 2, 98, SUAVE, 0.8, 4)
    _caja(d, 0, 66, ancho, 30, "resultados/metricas.json · una sección por actividad · gráficas PNG",
          fondo=AMBAR_CLARO, borde=AMBAR, color=TINTA, tamano=7.6)
    _flecha(d, ancho / 2, 65, ancho / 2, 44, SUAVE, 1, 5)
    _caja(d, 0, 6, ancho, 36, "Interfaz web (Flask): muestra métricas y gráficas, carga los modelos para predecir\n"
                              "y lanza las actividades en segundo plano", fondo=AZUL_CLARO, borde=AZUL, color=TINTA,
          fuente="Sans", tamano=7.4)
    return d


def diagrama_carga(total: str, bloque: str, bloques: int, indices: list[str]) -> Drawing:
    """Carga masiva de usuarios: generación, bloques, inserción en Atlas y verificación."""
    ancho, alto = ANCHO_UTIL, 214
    d = Drawing(ancho, alto)
    pasos = [("crear_usuario(i)", "semilla 42 + i"), ("Bloque", f"{bloque} documentos"),
             ("insert_many", "ordered=False"), ("MongoDB Atlas", "logistica_ia.usuarios")]
    sep = 24
    w = (ancho - (len(pasos) - 1) * sep) / len(pasos)
    y, h = 140, 44
    d.add(String(0, alto - 10, f"usuarios.insertar(coleccion, {total})", fontName="Mono-Bold", fontSize=7.6,
                 fillColor=VERDE))
    for i, (titulo, detalle) in enumerate(pasos):
        x = i * (w + sep)
        fondo = TINTA if i == len(pasos) - 1 else VERDE
        _caja(d, x, y, w, h, f"{titulo}\n{detalle}", fondo=fondo, borde=fondo, color=BLANCO, tamano=7.3)
        if i < len(pasos) - 1:
            _flecha(d, x + w + 1, y + h / 2, x + w + sep - 1, y + h / 2, VERDE, 1.2)
    # Bucle: se repite por cada bloque
    x1, x2 = w / 2, 2 * (w + sep) + w / 2
    d.add(Line(x2, y, x2, y - 14, strokeColor=SUAVE, strokeWidth=0.8))
    d.add(Line(x2, y - 14, x1, y - 14, strokeColor=SUAVE, strokeWidth=0.8))
    _flecha(d, x1, y - 14, x1, y - 1, SUAVE, 0.8, 4)
    d.add(String((x1 + x2) / 2, y - 24, f"se repite {bloques} veces (un viaje a Atlas por bloque)", fontName="Sans",
                 fontSize=6.6, fillColor=SUAVE, textAnchor="middle"))
    d.add(String(x2, y + h + 6, "folio repetido → E11000, se ignora", fontName="Sans", fontSize=6.2,
                 fillColor=ROJO, textAnchor="middle"))
    # Índices de la colección
    xa = 3 * (w + sep)
    for j, indice in enumerate(indices):
        d.add(String(xa + 4, y - 12 - j * 9.5, f"▪ {indice}", fontName="Mono", fontSize=6.1, fillColor=TINTA))
    _caja(d, 0, 62, ancho, 30, f"Verificación: count_documents(lote) = {total} · aggregate por tipo y estado · "
                               "dbStats (espacio del clúster)", fondo=AMBAR_CLARO, borde=AMBAR, color=TINTA, tamano=7.4)
    _flecha(d, xa + w - 8, y - 1, xa + w - 8, 93, SUAVE, 0.8, 4)
    _flecha(d, ancho / 2, 61, ancho / 2, 40, SUAVE, 1, 5)
    _caja(d, 0, 4, ancho, 34, "resultados/metricas.json, sección «usuarios»  →  página /usuarios: indicadores\n"
                              "y consulta paginada en vivo contra Atlas", fondo=AZUL_CLARO, borde=AZUL, color=TINTA,
          fuente="Sans", tamano=7.4)
    return d


def diagrama_cnn() -> Drawing:
    ancho, alto = ANCHO_UTIL, 118
    d = Drawing(ancho, alto)
    capas = [("Entrada", "1×28×28", 42, AZUL_CLARO, AZUL), ("Conv 3×3\n32 + ReLU", "32×28×28", 58, VERDE_CLARO, VERDE),
             ("MaxPool\n2×2", "32×14×14", 44, FONDO, SUAVE), ("Conv 3×3\n64 + ReLU", "64×14×14", 58, VERDE_CLARO, VERDE),
             ("MaxPool\n2×2", "64×7×7", 44, FONDO, SUAVE), ("Flatten", "3,136", 40, FONDO, SUAVE),
             ("Linear\n+ ReLU", "128", 50, AMBAR_CLARO, AMBAR), ("Linear", "10 dígitos", 46, AMBAR_CLARO, AMBAR)]
    n = len(capas)
    sep = (ancho - sum(c[2] for c in capas)) / (n - 1)
    x = 0
    for i, (nombre, forma, w, fondo, borde) in enumerate(capas):
        h = 46 if i not in (0, 7) else 40
        _caja(d, x, 46, w, h, nombre, fondo=fondo, borde=borde, tamano=6.8)
        d.add(String(x + w / 2, 30, forma, fontName="Mono", fontSize=6.4, fillColor=SUAVE, textAnchor="middle"))
        if i < n - 1:
            _flecha(d, x + w + 1, 69, x + w + sep - 1, 69, SUAVE, 0.8, 4)
        x += w + sep
    d.add(String(0, 8, "Adam (tasa 0.001) · entropía cruzada · lotes de 128 · 421,642 parámetros entrenables",
                 fontName="Sans", fontSize=7, fillColor=TINTA))
    return d


def diagrama_secuencia(actores: list[str], mensajes: list[tuple[int, int, str, bool]]) -> Drawing:
    """Diagrama de secuencia simple: (origen, destino, texto, es_respuesta)."""
    ancho = ANCHO_UTIL
    paso = 22
    alto = 44 + len(mensajes) * paso + 12
    d = Drawing(ancho, alto)
    columna = ancho / len(actores)
    xs = [columna * i + columna / 2 for i in range(len(actores))]
    for x, actor in zip(xs, actores):
        _caja(d, x - columna / 2 + 8, alto - 30, columna - 16, 26, actor, fondo=TINTA, borde=TINTA,
              color=BLANCO, tamano=7.2)
        d.add(Line(x, alto - 31, x, 6, strokeColor=BORDE, strokeWidth=0.9, strokeDashArray=[3, 3]))
    for i, (origen, destino, texto, respuesta) in enumerate(mensajes):
        y = alto - 48 - i * paso
        color = SUAVE if respuesta else VERDE
        if origen == destino:
            d.add(Line(xs[origen], y + 4, xs[origen] + 18, y + 4, strokeColor=color, strokeWidth=0.9))
            d.add(Line(xs[origen] + 18, y + 4, xs[origen] + 18, y - 6, strokeColor=color, strokeWidth=0.9))
            _flecha(d, xs[origen] + 18, y - 6, xs[origen] + 2, y - 6, color, 0.9, 4)
            if origen == len(actores) - 1:   # en la última columna el texto va a la izquierda para no salirse
                d.add(String(xs[origen] - 5, y - 3, texto, fontName="Sans", fontSize=6.6, fillColor=TINTA,
                             textAnchor="end"))
            else:
                d.add(String(xs[origen] + 24, y - 3, texto, fontName="Sans", fontSize=6.6, fillColor=TINTA))
            continue
        _flecha(d, xs[origen], y, xs[destino] + (-2 if destino > origen else 2), y, color, 0.9, 4.5)
        d.add(String((xs[origen] + xs[destino]) / 2, y + 3.5, texto, fontName="Mono" if texto.startswith(("GET", "POST")) else "Sans",
                     fontSize=6.6, fillColor=TINTA, textAnchor="middle"))
    return d
