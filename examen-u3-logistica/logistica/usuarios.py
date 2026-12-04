"""Módulo de usuarios: inserción masiva de 100,000 usuarios en MongoDB Atlas.

Los usuarios son los clientes registrados en la plataforma de envíos
(particulares, PyMEs y corporativos). Cada usuario se genera con su propio
generador aleatorio (semilla 42 + número de usuario), así el usuario 57,310
siempre tiene los mismos datos aunque la carga se haga en otro orden.

La carga se hace en bloques de 5,000 documentos con insert_many: un viaje a
Atlas por bloque en lugar de uno por usuario. Un índice único sobre el folio
vuelve la carga idempotente: si se interrumpe, al repetirla solo entran los
usuarios que faltan y Atlas rechaza los repetidos.
"""
from __future__ import annotations

import os
import random
import re
import threading
import time
import unicodedata
from datetime import date, timedelta
from math import ceil
from urllib.parse import quote_plus

from . import almacen, configuracion as cfg
from .configuracion import RUTAS, Rutas, avisar_consola

FECHA_REFERENCIA = date(2026, 12, 1)   # fija: los datos no cambian según el día de la carga
DIAS_HISTORIA = 5 * 365

# tipo: (proporción, envíos al mes mínimo, máximo, probabilidad de estar activo)
TIPOS = {
    "Particular": (0.70, 0, 6, 0.88),
    "PyME": (0.22, 5, 60, 0.94),
    "Corporativo": (0.08, 50, 400, 0.98),
}
# (estado, ciudad, lada, peso relativo)
CIUDADES = [
    ("Ciudad de México", "Ciudad de México", "55", 18), ("Jalisco", "Guadalajara", "33", 11),
    ("Nuevo León", "Monterrey", "81", 10), ("Estado de México", "Toluca", "722", 8),
    ("Puebla", "Puebla", "222", 6), ("Guanajuato", "León", "477", 6),
    ("Querétaro", "Querétaro", "442", 5), ("Baja California", "Tijuana", "664", 5),
    ("Yucatán", "Mérida", "999", 4), ("Veracruz", "Veracruz", "229", 4),
    ("Chihuahua", "Ciudad Juárez", "656", 4), ("Sonora", "Hermosillo", "662", 3),
    ("Coahuila", "Saltillo", "844", 3), ("San Luis Potosí", "San Luis Potosí", "444", 3),
    ("Sinaloa", "Culiacán", "667", 3), ("Quintana Roo", "Cancún", "998", 3),
    ("Michoacán", "Morelia", "443", 3), ("Aguascalientes", "Aguascalientes", "449", 2),
    ("Oaxaca", "Oaxaca de Juárez", "951", 2), ("Tamaulipas", "Reynosa", "899", 2),
]
NOMBRES = ["Ana", "Luis", "María", "José", "Carmen", "Juan", "Lucía", "Miguel", "Sofía", "Carlos",
           "Valeria", "Jorge", "Fernanda", "Ricardo", "Daniela", "Alejandro", "Gabriela", "Fernando",
           "Paola", "Raúl", "Andrea", "Héctor", "Mariana", "Diego", "Karla", "Óscar", "Ximena",
           "Sergio", "Brenda", "Iván", "Regina", "Emilio", "Renata", "Santiago", "Camila", "Adrián",
           "Itzel", "Rodrigo", "Abril", "Tomás"]
APELLIDOS = ["García", "Hernández", "Martínez", "López", "González", "Pérez", "Rodríguez", "Sánchez",
             "Ramírez", "Cruz", "Flores", "Gómez", "Morales", "Vázquez", "Reyes", "Jiménez", "Torres",
             "Díaz", "Gutiérrez", "Ruiz", "Mendoza", "Aguilar", "Ortiz", "Castillo", "Romero",
             "Álvarez", "Chávez", "Ramos", "Herrera", "Medina", "Navarro", "Salazar", "Rojas",
             "Domínguez", "Vargas", "Castro", "Ibarra", "Luna", "Soto", "Cervantes"]
GIROS = ["Comercializadora", "Distribuidora", "Ferretería", "Abarrotes", "Farmacia", "Papelería",
         "Refaccionaria", "Boutique", "Tecnología", "Mueblería", "Importadora", "Panificadora"]
INDICES = [
    ([("folio", 1)], {"name": "folio_unico", "unique": True}),
    ([("correo", 1)], {"name": "correo_unico", "unique": True}),
    ([("tipo", 1), ("folio", 1)], {"name": "tipo_folio"}),
    ([("lote", 1)], {"name": "lote"}),
]
PATRON_FOLIO = re.compile(r"^USR-\d{1,6}$", re.IGNORECASE)
CAMPOS_TEXTO = ["nombre", "correo", "ciudad", "estado", "empresa"]

_PESOS_CIUDAD = [c[3] for c in CIUDADES]
_PESOS_TIPO = [t[0] for t in TIPOS.values()]


class ConfiguracionFaltante(RuntimeError):
    """No hay datos de conexión a MongoDB en el .env ni en el entorno."""


# ---------------------------------------------------------------------------
# Generación de usuarios
# ---------------------------------------------------------------------------
def _sin_acentos(texto: str) -> str:
    return unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()


def folio(indice: int) -> str:
    return f"USR-{indice + 1:06d}"


def crear_usuario(indice: int, lote: str = cfg.LOTE_USUARIOS) -> dict:
    """Usuario número `indice` (desde 0). Siempre devuelve el mismo documento."""
    rng = random.Random(cfg.SEMILLA * 1_000_003 + indice)
    nombre = rng.choice(NOMBRES)
    paterno, materno = rng.choice(APELLIDOS), rng.choice(APELLIDOS)
    tipo = rng.choices(list(TIPOS), weights=_PESOS_TIPO)[0]
    _, minimo, maximo, p_activo = TIPOS[tipo]
    estado, ciudad, lada, _ = rng.choices(CIUDADES, weights=_PESOS_CIUDAD)[0]
    dominio = "correo.example" if tipo == "Particular" else "empresa.example"
    usuario = {
        "folio": folio(indice),
        "nombre": f"{nombre} {paterno} {materno}",
        "correo": f"{_sin_acentos(nombre)}.{_sin_acentos(paterno)}{indice + 1}@{dominio}".lower(),
        "telefono": lada + "".join(rng.choices("0123456789", k=10 - len(lada))),
        "tipo": tipo,
        "estado": estado,
        "ciudad": ciudad,
        "envios_mes": rng.randint(minimo, maximo),
        "fecha_registro": (FECHA_REFERENCIA - timedelta(days=rng.randint(0, DIAS_HISTORIA))).isoformat(),
        "activo": rng.random() < p_activo,
        "lote": lote,
    }
    if tipo != "Particular":
        sufijo = " S.A. de C.V." if tipo == "Corporativo" else ""
        usuario["empresa"] = f"{rng.choice(GIROS)} {paterno}{sufijo}"
    return usuario


def generar(inicio: int, fin: int, lote: str = cfg.LOTE_USUARIOS) -> list[dict]:
    return [crear_usuario(i, lote) for i in range(inicio, fin)]


# ---------------------------------------------------------------------------
# Conexión a MongoDB Atlas
# ---------------------------------------------------------------------------
_CLIENTE = None
_CANDADO = threading.Lock()


def _cargar_env():
    if not cfg.ARCHIVO_ENV.exists():
        return
    try:
        from dotenv import load_dotenv
    except ImportError:   # lectura mínima si python-dotenv no está instalado
        for linea in cfg.ARCHIVO_ENV.read_text(encoding="utf-8").splitlines():
            clave, signo, valor = linea.partition("=")
            if signo and not clave.strip().startswith("#"):
                os.environ.setdefault(clave.strip(), valor.strip().strip('"').strip("'"))
        return
    load_dotenv(cfg.ARCHIVO_ENV, override=False)


def uri_mongo() -> str:
    """MONGODB_URI tal cual, o la cadena armada con MONGO_USER, MONGO_PASSWORD y MONGO_CLUSTER."""
    _cargar_env()
    if os.getenv("MONGODB_URI"):
        return os.environ["MONGODB_URI"]
    datos = {n: os.getenv(n) for n in ("MONGO_USER", "MONGO_PASSWORD", "MONGO_CLUSTER")}
    faltan = [n for n, v in datos.items() if not v]
    if faltan:
        raise ConfiguracionFaltante(
            f"Faltan {', '.join(faltan)} en {cfg.ARCHIVO_ENV.name}. Copia .env.example como .env y "
            "escribe los datos de tu clúster de MongoDB Atlas.")
    # quote_plus codifica los caracteres especiales de la contraseña (@, :, /, #…)
    return (f"mongodb+srv://{quote_plus(datos['MONGO_USER'])}:{quote_plus(datos['MONGO_PASSWORD'])}"
            f"@{datos['MONGO_CLUSTER']}/?retryWrites=true&w=majority&appName=LogiMexIA")


def cliente():
    """Un solo MongoClient por proceso: abrir la conexión TLS con Atlas es lo más lento."""
    global _CLIENTE
    with _CANDADO:
        if _CLIENTE is None:
            from pymongo import MongoClient
            _CLIENTE = MongoClient(uri_mongo(), serverSelectionTimeoutMS=cfg.TIEMPO_ESPERA_MONGO_MS,
                                   connectTimeoutMS=cfg.TIEMPO_ESPERA_MONGO_MS)
        return _CLIENTE


def coleccion():
    return cliente()[cfg.BASE_MONGO][cfg.COLECCION_USUARIOS]


def uso_cluster_mb(conexion) -> float | None:
    """Datos + índices de todas las bases: es lo que Atlas M0 compara contra 512 MB.
    None si el servidor no permite medirlo."""
    try:
        total = 0
        for nombre in conexion.list_database_names():
            if nombre in ("admin", "local", "config"):
                continue
            estadisticas = conexion[nombre].command("dbStats")
            total += estadisticas.get("dataSize", 0) + estadisticas.get("indexSize", 0)
        return round(total / 1024 ** 2, 1)
    except Exception:  # mongomock y usuarios sin permiso de dbStats
        return None


def version_servidor(conexion) -> str | None:
    try:
        return conexion.server_info().get("version")
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Inserción masiva
# ---------------------------------------------------------------------------
def crear_indices(col) -> list[str]:
    for campos, opciones in INDICES:
        col.create_index(campos, **opciones)
    return [opciones["name"] for _, opciones in INDICES]


def insertar_bloque(col, documentos: list[dict]) -> int:
    """Inserta un bloque en un solo viaje. ordered=False sigue con el resto del bloque
    aunque algún folio ya exista; esos duplicados (código 11000) se ignoran."""
    from pymongo.errors import BulkWriteError

    try:
        return len(col.insert_many(documentos, ordered=False).inserted_ids)
    except BulkWriteError as exc:
        errores = exc.details.get("writeErrors", [])
        if any(error.get("code") != 11000 for error in errores):
            raise
        return exc.details.get("nInserted", 0)


def _primer_faltante(col, previos: int, lote: str) -> int:
    """Índice desde el que hay que continuar una carga interrumpida."""
    if not previos:
        return 0
    ultimo = col.find_one({"lote": lote}, {"folio": 1}, sort=[("folio", -1)])
    numero = int(ultimo["folio"].split("-")[1]) if ultimo else 0
    # Sin huecos (lo normal), se sigue tras el último folio; con huecos se repasa todo
    # y el índice único descarta lo que ya está.
    return numero if numero == previos else 0


def resumir(col) -> dict:
    """Conteos por tipo y por estado calculados en el servidor con aggregate."""
    por_tipo = list(col.aggregate([
        {"$group": {"_id": "$tipo", "usuarios": {"$sum": 1},
                    "activos": {"$sum": {"$cond": ["$activo", 1, 0]}},
                    "envios_promedio": {"$avg": "$envios_mes"}}},
        {"$sort": {"usuarios": -1}},
    ]))
    por_estado = list(col.aggregate([
        {"$group": {"_id": "$estado", "usuarios": {"$sum": 1}}},
        {"$sort": {"usuarios": -1}}, {"$limit": 8},
    ]))
    total = sum(t["usuarios"] for t in por_tipo)
    return {
        "total": total,
        "activos": sum(t["activos"] for t in por_tipo),
        "por_tipo": [{"tipo": t["_id"], "usuarios": t["usuarios"], "activos": t["activos"],
                      "envios_promedio": round(t["envios_promedio"] or 0, 1)} for t in por_tipo],
        "por_estado": [{"estado": e["_id"], "usuarios": e["usuarios"]} for e in por_estado],
    }


def insertar(col, cantidad: int = cfg.TOTAL_USUARIOS, bloque: int = cfg.BLOQUE_USUARIOS,
             avisar=avisar_consola, rutas: Rutas = RUTAS, lote: str = cfg.LOTE_USUARIOS,
             limite_mb: float = cfg.LIMITE_ATLAS_MB) -> dict:
    """Inserta `cantidad` usuarios en bloques, verifica el conteo y guarda la sección
    «usuarios» de metricas.json. Si ya estaban todos, solo verifica."""
    if cantidad < 1 or bloque < 1:
        raise ValueError("La cantidad y el tamaño de bloque deben ser positivos.")
    conexion = col.database.client
    avisar(f"Conectando con MongoDB (base {col.database.name}, colección {col.name})…")
    version = version_servidor(conexion)
    uso_antes = uso_cluster_mb(conexion)
    if version:
        avisar(f"Servidor MongoDB {version}"
               + (f" · espacio usado en el clúster: {uso_antes:,.1f} MB de 512 MB" if uso_antes is not None else ""))

    indices = crear_indices(col)
    avisar(f"Índices listos: {', '.join(indices)}.")
    previos = col.count_documents({"lote": lote})
    desde = _primer_faltante(col, previos, lote)
    faltan = max(0, cantidad - previos)

    anterior = almacen.leer_metricas(rutas).get("usuarios", {})
    insertados, segundos = 0, 0.0
    if faltan == 0:
        avisar(f"Ya están los {previos:,} usuarios del lote «{lote}»: no se inserta nada, solo se verifica.")
    else:
        estimado = faltan * cfg.BYTES_POR_USUARIO / 1024 ** 2
        if uso_antes is not None and uso_antes + estimado > limite_mb:
            raise RuntimeError(
                f"El clúster ya usa {uso_antes:,.1f} MB y esta carga sumaría ~{estimado:,.1f} MB: se pasaría del "
                f"límite de seguridad de {limite_mb:,.0f} MB. No se insertó nada.")
        if previos:
            avisar(f"Hay {previos:,} usuarios de una carga anterior: se continúa desde {folio(desde)}.")
        bloques = ceil((cantidad - desde) / bloque)
        avisar(f"Insertando {faltan:,} usuarios en {bloques} bloques de hasta {bloque:,} (≈ {estimado:,.1f} MB)…")
        inicio = time.perf_counter()
        for numero, primero in enumerate(range(desde, cantidad, bloque), start=1):
            ultimo = min(primero + bloque, cantidad)
            insertados += insertar_bloque(col, generar(primero, ultimo, lote))
            transcurrido = time.perf_counter() - inicio
            avisar(f"  bloque {numero:>2}/{bloques} · {previos + insertados:>7,} / {cantidad:,} usuarios · "
                   f"{insertados / transcurrido:,.0f} docs/s")
        segundos = time.perf_counter() - inicio

    total_lote = col.count_documents({"lote": lote})
    if total_lote < cantidad:
        raise RuntimeError(f"Verificación fallida: hay {total_lote:,} usuarios del lote y se esperaban {cantidad:,}.")
    avisar(f"Verificación: {total_lote:,} usuarios del lote «{lote}» en la colección.")
    resumen = resumir(col)
    uso_despues = uso_cluster_mb(conexion)
    ejemplo = col.find_one({"lote": lote}, {"_id": 0}, sort=[("folio", 1)])

    if insertados:
        medicion = {"segundos": round(segundos, 1), "docs_por_segundo": round(insertados / segundos),
                    "insertados": insertados, "bloques": ceil(insertados / bloque)}
        avisar(f"Inserción terminada en {segundos:,.1f} s ({insertados / segundos:,.0f} docs/s).")
    else:   # se conserva la medición de la carga original
        medicion = {k: anterior.get(k) for k in ("segundos", "docs_por_segundo", "insertados", "bloques")}
    return almacen.guardar_seccion("usuarios", {
        **resumen, **medicion, "solicitados": cantidad, "lote_total": total_lote, "bloque": bloque,
        "base": col.database.name, "coleccion": col.name, "lote": lote, "servidor": version,
        "uso_mb_antes": uso_antes if insertados else anterior.get("uso_mb_antes", uso_antes),
        "uso_mb_despues": uso_despues, "limite_mb": limite_mb, "indices": indices, "ejemplo": ejemplo,
    }, rutas)


def ejecutar(rutas: Rutas = RUTAS, avisar=avisar_consola, cantidad: int | None = None, col=None) -> dict:
    """Punto de entrada de la consola y de la interfaz web."""
    return insertar(col if col is not None else coleccion(), cantidad or cfg.TOTAL_USUARIOS,
                    avisar=avisar, rutas=rutas)


# ---------------------------------------------------------------------------
# Consulta paginada para la interfaz web
# ---------------------------------------------------------------------------
def filtro_busqueda(texto: str = "", tipo: str = "") -> dict:
    filtro: dict = {}
    if tipo in TIPOS:
        filtro["tipo"] = tipo
    texto = texto.strip()
    if PATRON_FOLIO.match(texto):
        filtro["folio"] = folio(int(texto.split("-")[1]) - 1)
    elif texto:
        # re.escape evita que «(» o «*» se interpreten como expresión regular
        patron = {"$regex": re.escape(texto), "$options": "i"}
        filtro["$or"] = [{campo: patron} for campo in CAMPOS_TEXTO]
    return filtro


def buscar(col, texto: str = "", tipo: str = "", pagina: int = 1,
           por_pagina: int = cfg.USUARIOS_POR_PAGINA) -> dict:
    """Una página de usuarios ordenados por folio (usa el índice, no ordena en memoria)."""
    filtro = filtro_busqueda(texto, tipo)
    total = col.count_documents(filtro) if filtro else col.estimated_document_count()
    paginas = max(1, ceil(total / por_pagina))
    pagina = min(max(1, pagina), paginas)
    documentos = list(col.find(filtro, {"_id": 0, "lote": 0}).sort("folio", 1)
                      .skip((pagina - 1) * por_pagina).limit(por_pagina))
    return {"usuarios": documentos, "total": total, "pagina": pagina, "paginas": paginas,
            "coleccion_total": col.estimated_document_count() if filtro else total,
            "desde": (pagina - 1) * por_pagina + 1 if total else 0,
            "hasta": (pagina - 1) * por_pagina + len(documentos)}
