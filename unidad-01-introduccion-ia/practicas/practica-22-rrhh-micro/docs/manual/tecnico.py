"""Contenido del manual técnico de RRHH Micro."""
from __future__ import annotations

from . import diagramas
from .estilo import ACENTO, TINTA

ARCHIVO = "Manual_Tecnico.pdf"

RUTAS = {
    "panel.inicio": "Panel general: indicadores, gráficas y solicitudes por atender.",
    "empleados.lista": "Lista paginada con búsqueda y filtros por departamento y estado.",
    "empleados.nuevo": "Formulario de alta (GET) y registro con validación (POST).",
    "empleados.ficha": "Ficha: datos, vacaciones, asistencia reciente y permisos.",
    "empleados.editar": "Edición con las mismas validaciones del alta.",
    "empleados.estado": "Dar de baja o reactivar; el historial se conserva.",
    "empleados.eliminar": "Borra al empleado con su asistencia y sus permisos.",
    "asistencia.dia": "Asistencia de hoy, empleado por empleado, con el resumen del día.",
    "asistencia.entrada": "Registra la entrada y calcula el retardo.",
    "asistencia.salida": "Registra la salida y el tiempo trabajado.",
    "permisos.lista": "Formulario de solicitud y lista filtrable de solicitudes.",
    "permisos.solicitar": "Valida y guarda una solicitud como Pendiente.",
    "permisos.resolver": "Aprueba o rechaza una solicitud que sigue pendiente.",
    "reportes.asistencia": "Totales por día y empleados con más retardos en un periodo.",
    "reportes.asistencia_csv": "El detalle del periodo en CSV (UTF-8 con BOM para Excel).",
    "reportes.nomina": "Nómina mensual y quincenal por departamento.",
    "reportes.nomina_csv": "CSV de la quincena: toda la plantilla o un departamento.",
    "reportes.atlas": "Colecciones, carga masiva, índices y espacio del clúster.",
}

USO_INDICES = {
    "nombre_id": "Lista de empleados en orden alfabético sin ordenar en memoria.",
    "activo_nombre_id": "Asistencia del día, lista de permisos y filtro «Activos».",
    "depto_nombre_id": "Filtro por departamento con el mismo orden.",
    "correo": "Revisar que un correo no esté repetido.",
    "empleado_fecha_unico": "Impide dos registros del mismo empleado en un día.",
    "fecha_empleado": "Asistencia de un día, panel y reporte por periodo.",
    "estado_inicio": "Pestañas Pendientes, Aprobadas y Rechazadas.",
    "inicio": "Todas las solicitudes por fecha y ausencias de hoy.",
    "empleado_inicio": "Traslapes, saldo de vacaciones e historial de la ficha.",
}

PRUEBAS = {
    "PruebasCalculos": "Días de vacaciones por ley, días hábiles, antigüedad en texto, paginación, tolerancia, "
                       "estados de la jornada, formatos cortos y reloj fijo.",
    "PruebasValidacion": "Formulario de empleado: normalización, un error por campo y campos opcionales vacíos.",
    "PruebasConBase": "Contra una base mongomock con empleados de la carga masiva: búsqueda, correo repetido, saldo "
                      "de vacaciones, entrada y salida, bajas, reglas de permisos, resolución única, eliminación "
                      "en cascada, indicadores y reportes.",
    "PruebasWeb": "Todas las páginas responden sin estilos ni scripts en línea, encabezados de seguridad, CSRF, "
                  "alta y edición, baja y eliminación, asistencia, permisos, CSV, identificadores inválidos y "
                  "página de error sin Atlas.",
}


def portada(ctx) -> dict:
    return {"titulo": "Manual técnico", "antetitulo": "DOCUMENTACIÓN TÉCNICA",
            "subtitulo": "Arquitectura, datos, reglas del negocio, seguridad y operación de RRHH Micro",
            "subtitulo_lineas": ["Arquitectura, datos, reglas del negocio,", "seguridad y operación del sistema"],
            "cifras": [(ctx["empleados_texto"], "empleados en\nMongoDB Atlas"), (str(len(ctx["rutas"])), "rutas\nHTTP"),
                       (str(len(ctx["indices"])), "índices en\ntres colecciones"),
                       (str(ctx["total_pruebas"]), "pruebas\nautomáticas")],
            "color": TINTA, "color_2": ACENTO, "banda": TINTA, "version": ctx["cfg"].VERSION, "fecha": ctx["fecha"],
            "indice_nota": "El manual sigue el camino de una petición: de la arquitectura a los datos, de las reglas "
                           "a la seguridad y, al final, cómo instalar, probar y operar el sistema."}


def construir(m, ctx):
    cfg = ctx["cfg"]
    atlas = ctx["atlas"]
    conteos = atlas["colecciones"] if atlas else None

    # ------------------------------------------------------------------ 1
    m.capitulo("Visión general",
               "Qué es RRHH Micro, qué resuelve, con qué está hecho y qué cambió respecto de la versión "
               "original de la práctica 22.")
    m.seccion("Qué resuelve")
    m.p("RRHH Micro es una aplicación web para llevar los recursos humanos de una microempresa: el expediente "
        "de cada persona, la asistencia diaria con sus retardos, las solicitudes de vacaciones, permisos e "
        "incapacidades y los reportes que se piden cada quincena. Funciona en el navegador, guarda todo en "
        "MongoDB Atlas y está probada con la colección de **100,000 empleados** que creó `insertar_100k.py`.")
    m.cifras([(ctx["empleados_texto"], "empleados en la colección"), ("5", "módulos en la barra superior"),
              (str(len(ctx["rutas"])), "rutas HTTP"), (str(ctx["total_pruebas"]), "pruebas automáticas")])
    m.tabla(["Módulo", "Qué hace"], [
        ["Panel", "Resume el día: plantilla activa, asistencia, puntualidad, permisos pendientes, nómina mensual y "
                  "antigüedad de la plantilla."],
        ["Empleados", "Alta, edición, baja, reactivación y eliminación; búsqueda por nombre, puesto o correo; ficha "
                      "con saldo de vacaciones, asistencia reciente y permisos."],
        ["Asistencia", "Entrada y salida con un clic; retardo según el turno y la tolerancia; resumen del día."],
        ["Permisos", "Solicitudes en días hábiles con revisión de traslapes y saldo de vacaciones; aprobación y "
                     "rechazo."],
        ["Reportes", "Asistencia por periodo, nómina por departamento, estado de la base en Atlas y descargas CSV."],
    ], [0.18, 0.82])

    m.seccion("Tecnologías")
    v = ctx["versiones"]
    m.tabla(["Pieza", "Versión", "Para qué se usa"], [
        ["Python", v.get("python", "3.12"), "Lenguaje de toda la aplicación y de los scripts."],
        ["Flask", v.get("flask", "3"), "Servidor web, rutas (blueprints), sesiones y plantillas."],
        ["Jinja2", v.get("jinja2", "3"), "Plantillas HTML con macros y filtros propios."],
        ["pymongo", v.get("pymongo", "4"), "Controlador oficial de MongoDB (conexión `mongodb+srv`)."],
        ["MongoDB Atlas", ctx["version_mongo"], "Base de datos en la nube, clúster gratuito M0 de 512 MB."],
        ["python-dotenv", v.get("python-dotenv", "1"), "Lee las credenciales del archivo `.env`."],
        ["mongomock", v.get("mongomock", "4"), "Base de datos en memoria para las pruebas, sin internet."],
        ["reportlab", v.get("reportlab", "4"), "Genera estos dos manuales en PDF."],
    ], [0.2, 0.15, 0.65], derecha=())
    m.p("La interfaz no usa bibliotecas de JavaScript ni hojas de estilo externas: las gráficas son SVG que arma "
        "el servidor y el único archivo de JavaScript (`app.js`, 20 líneas) pide confirmación antes de las "
        "acciones que no se pueden deshacer. Eso permite una política de seguridad de contenido estricta "
        "(capítulo 6) y que la página cargue rápido en un celular.")

    m.seccion("De la versión original a la 2.0")
    m.p("La práctica entregaba un `app.py` de 237 líneas con cuatro pantallas y la carga masiva de 100,000 "
        "empleados. La versión 2.0 conserva los datos, los nombres de las colecciones y el script de la carga, y "
        "rehace todo lo demás:")
    m.tabla(["Tema", "Versión original", "Versión 2.0"], [
        ["Estructura", "Todo en `app.py`; la conexión a Atlas se abría al importar el archivo.",
         "Paquete `rrhh` con fábrica `crear_app`, cinco blueprints, servicios sin Flask y conexión perezosa."],
        ["Seguridad", "`secret_key` fija de ejemplo, `debug=True`, sin CSRF ni encabezados.",
         "Clave aleatoria si falta, depuración apagada, token CSRF en cada POST, CSP estricta."],
        ["Validación", "Se guardaba lo que llegara; un salario inválido se convertía en 0.",
         "Revisión por campo con mensajes claros; el formulario conserva lo escrito."],
        ["Fecha y hora", "`date.today()` del servidor (UTC en la nube).",
         "Hora de la empresa: `America/Mexico_City`."],
        ["Asistencia", "Sin turnos ni retardos; un doble clic podía duplicar la entrada.",
         "Turnos, tolerancia, retardo en minutos, tiempo trabajado e índice único por día."],
        ["Permisos", "Solo revisaba que el fin no fuera antes del inicio; cargaba todas las solicitudes.",
         "Días hábiles, límites, traslapes y saldo de vacaciones; lista paginada; resolución atómica."],
        ["Vacaciones", "No existían.", "Días por ley (reforma 2023), periodo vigente, saldo y prima vacacional."],
        ["Panel y reportes", "Cuatro números en el panel.", "Gráficas, reporte de asistencia, nómina, estado "
                                                            "de Atlas y descargas CSV."],
        ["Índices", "Tres, ninguno único.", f"{len(ctx['indices'])} índices; el de asistencia es único."],
        ["Pruebas", "Ninguna.", f"{ctx['total_pruebas']} pruebas con mongomock."],
    ], [0.16, 0.38, 0.46])
    m.nota("`insertar_100k.py` se conserva **sin cambios**: el documento que genera es el formato de referencia "
           "de la colección `empleados` y las pruebas lo usan para crear sus datos. La versión 2.0 se adapta a "
           "esos documentos, no al revés (sección 4.3).", "importante")

    # ------------------------------------------------------------------ 2
    m.capitulo("Arquitectura",
               "Cómo se reparte el trabajo entre capas, cómo nace la aplicación y cómo se conecta con "
               "MongoDB Atlas.")
    m.seccion("Capas")
    m.p("Cada capa solo conoce a la de abajo. Las rutas de `rrhh.web` reciben la petición, piden los datos a "
        "`rrhh.servicios` y eligen la plantilla; los servicios aplican las reglas y hablan con MongoDB por medio "
        "de `rrhh.db`. Los servicios no importan Flask: se pueden usar desde un script o una prueba sin servidor.")
    m.dibujo(diagramas.arquitectura(conteos), "Capas de RRHH Micro y lo que viaja entre ellas.")
    m.tabla(["Capa", "Paquete", "Responsabilidad"], [
        ["Presentación", "`rrhh.web`", "Rutas, lectura de formularios y parámetros, mensajes flash, redirecciones "
                                       "y descargas CSV."],
        ["Plantillas", "`rrhh/templates`", "HTML con herencia (`base.html`) y macros (`_macros.html`) para "
                                           "avatares, insignias, barras, anillos y paginación."],
        ["Negocio", "`rrhh.servicios`", "Validaciones, cálculos de la LFT, retardos, permisos, indicadores y "
                                        "reportes con aggregate."],
        ["Datos", "`rrhh.db`, `rrhh.indices`", "Conexión única a Atlas y definición de los índices."],
        ["Transversal", "`rrhh.config`, `rrhh.utilidades`, `rrhh.seguridad`",
         "Constantes, fechas, paginación, búsqueda segura, CSRF y encabezados."],
    ], [0.17, 0.3, 0.53], mono=())

    m.seccion("Fábrica de la aplicación")
    m.p("`crear_app` arma una aplicación nueva cada vez que se llama. Recibe opcionalmente la base de datos: "
        "en producción no se pasa nada y se usa Atlas; en las pruebas se pasa una base de mongomock. La base se "
        "guarda como una función en `app.extensions`, así la conexión solo se abre cuando una página la necesita.")
    m.codigo('''
        def crear_app(db=None, configuracion: dict | None = None) -> Flask:
            cargar_env()
            app = Flask(__name__)
            app.config.update(SECRET_KEY=seguridad.clave_secreta(), JSON_AS_ASCII=False,
                              MAX_CONTENT_LENGTH=64 * 1024)          # los formularios son pequeños
            app.config.update(configuracion or {})
            app.extensions["rrhh_db"] = (lambda: db) if db is not None else get_db

            seguridad.instalar(app)     # CSRF y encabezados
            formato.instalar(app)       # filtros de Jinja: moneda, fecha, periodo...
            registrar(app)              # los cinco blueprints
            ...                         # páginas de error 400, 404, 405 y 503
            return app
    ''', "rrhh/__init__.py")
    m.p("Los errores de MongoDB y la falta de credenciales no muestran una traza: se atrapan y se responde con "
        "la página `error.html` y el código **503**, con los pasos para revisar el `.env` y el acceso de red en "
        "Atlas. Los identificadores mal formados responden **404** y un POST sin token, **400**.")

    m.seccion("Estructura de carpetas")
    m.codigo('''
        practica-22-rrhh-micro/
        ├── app.py               arranca el servidor con crear_app()
        ├── insertar_100k.py     carga masiva original de 100,000 empleados (sin cambios)
        ├── db.py                puente: insertar_100k.py importa get_db desde aquí
        ├── crear_indices.py     crea los índices definidos en rrhh/indices.py
        ├── datos_demo.py        asistencias y permisos de ejemplo (lote demo_manual)
        ├── ejecutar.sh          web · indices · carga · demo · pruebas · manuales
        ├── requirements.txt     .env.example     README.md
        ├── rrhh/
        │   ├── __init__.py      crear_app(): configuración, seguridad, errores y blueprints
        │   ├── config.py        constantes del negocio y variables de entorno
        │   ├── db.py            .env, cadena de conexión y cliente único
        │   ├── indices.py       índices que necesitan las consultas
        │   ├── seguridad.py     clave de sesión, CSRF y encabezados HTTP
        │   ├── utilidades.py    fechas, días hábiles, paginación y búsqueda segura
        │   ├── servicios/       empleados · asistencia · permisos · panel · sistema
        │   ├── web/             blueprints y filtros de Jinja (formato.py)
        │   ├── templates/       base, macros y una plantilla por pantalla
        │   └── static/          estilos.css · app.js · logo.svg
        ├── tests/               base.py · test_servicios.py · test_web.py
        └── docs/                manuales PDF, capturas y su generador
    ''')

    m.seccion("Conexión con MongoDB Atlas")
    m.p("`rrhh/db.py` busca el `.env` en la carpeta de la práctica y, si no está, en la carpeta de arriba. "
        "Acepta las tres variables `MONGO_USER`, `MONGO_PASSWORD` y `MONGO_CLUSTER` (el usuario y la contraseña "
        "se codifican para la URL) o una cadena completa en `MONGODB_URI`. La base es `rrhh_micro` salvo que "
        "`RRHH_DB` diga otra.")
    m.codigo('''
        def cliente():
            """Un solo MongoClient por proceso (seguro entre hilos)."""
            global _cliente
            with _candado:
                if _cliente is None:
                    from pymongo import MongoClient
                    _cliente = MongoClient(uri(), serverSelectionTimeoutMS=cfg.TIEMPO_ESPERA_MS, tz_aware=False)
                return _cliente
    ''', "rrhh/db.py")
    m.p(f"El tiempo de espera es de {cfg.TIEMPO_ESPERA_MS // 1000} segundos: si Atlas no responde (sin internet o "
        "con la IP sin autorizar), la página de error aparece pronto en lugar de dejar al navegador esperando. "
        "El servidor se ejecuta con `threaded=True`, así que varias peticiones comparten el mismo cliente.")

    # ------------------------------------------------------------------ 3
    m.capitulo("Módulos y rutas",
               "Qué hace cada archivo del paquete y qué responde cada dirección de la aplicación.")
    m.seccion("El paquete rrhh")
    m.tabla(["Archivo", "Contenido principal"], [
        ["`config.py`", "Nombre y versión, zona horaria, turnos, tolerancia, departamentos, tipos y estados de "
                        "permiso, límites (salario, días, motivo) y tamaño de página."],
        ["`utilidades.py`", "`ahora()` y `hoy()` en la zona de la empresa, `dias_habiles`, `periodo`, `paginar` "
                            "(solo trae la página pedida) y `filtro_texto` (búsqueda con `re.escape`)."],
        ["`servicios/empleados.py`", "`validar`, `normalizar`, `buscar`, `crear`, `actualizar`, `cambiar_estado`, "
                                     "`eliminar`, `dias_por_ley`, `antiguedad` y `vacaciones`."],
        ["`servicios/asistencia.py`", "`turno`, `minutos_retardo`, `registrar_entrada`, `registrar_salida`, "
                                      "`estado`, `del_dia`, `resumen_dia`, `reporte` y `filas_csv`."],
        ["`servicios/permisos.py`", "`validar` (fechas, traslapes, saldo), `crear`, `resolver`, `listar`, "
                                    "`conteos`, `pendientes`, `ausentes` y `opciones_empleados`."],
        ["`servicios/panel.py`", "`por_departamento`, `antiguedad`, `totales`, `indicadores` y el CSV de nómina."],
        ["`servicios/sistema.py`", "Estado de Atlas: conteos, documento de ejemplo, índices y espacio usado."],
        ["`web/*.py`", "Un blueprint por sección y `formato.py` con los filtros de Jinja."],
    ], [0.3, 0.7], fuerte=(), mono=(0,))

    m.seccion("Rutas HTTP")
    m.p("Todas las acciones que cambian datos usan **POST** con token CSRF; las consultas usan **GET** y "
        "guardan sus filtros en la URL, así una lista filtrada se puede recargar o compartir.")
    filas = [[" · ".join(metodos), f"`{regla}`", RUTAS.get(endpoint, "")] for metodos, regla, endpoint in ctx["rutas"]]
    m.tabla(["Método", "Ruta", "Qué hace"], filas, [0.13, 0.42, 0.45], fuerte=())

    m.seccion("Plantillas, estilos y gráficas")
    m.p("`base.html` dibuja la barra superior y marca la sección activa con `request.blueprint`. Las piezas que "
        "se repiten viven en `_macros.html`: el avatar con las iniciales y el color del departamento, la insignia "
        "de estado, la barra horizontal, el anillo de puntualidad, la paginación y el campo oculto del token.")
    m.p("Las gráficas se generan como SVG en el servidor. El anillo, por ejemplo, usa un círculo de radio "
        "15.915 (circunferencia de 100) y `stroke-dasharray` para que cada tramo mida su porcentaje. Como no hay "
        "estilos en línea ni scripts incrustados, la política de seguridad puede prohibirlos por completo.")
    m.tabla(["Filtro de Jinja", "Ejemplo de salida"], [
        ["`moneda`", "$14,433.85"], ["`moneda_compacta`", "$1,296.9 M (para indicadores)"],
        ["`numero`", "89,851"], ["`fecha`", "3 dic 2026"], ["`periodo`", "15–21 dic 2026 · 25 nov – 1 dic 2026"],
        ["`dia_semana`", "Mié 25 nov"], ["`duracion`", "8 h 15 min"], ["`iniciales`", "AQ"],
        ["`tono`", "tono-3 (color del departamento)"],
    ], [0.3, 0.7], fuerte=(), mono=(0,))

    # ------------------------------------------------------------------ 4
    m.capitulo("Modelo de datos",
               "Las tres colecciones, sus campos, cómo conviven con la carga masiva y los índices que hacen "
               "posible trabajar con 100,000 documentos.")
    m.seccion("Colecciones")
    m.p("MongoDB no exige un esquema, pero la aplicación sí sigue uno. Hay una colección por entidad y la "
        "relación se guarda en `empleado_id`. Asistencias y permisos copian el nombre y el departamento del "
        "empleado al crearse: así el reporte, el CSV y la lista de permisos no tienen que consultar la colección "
        "de 100,000 empleados por cada fila.")
    m.dibujo(diagramas.modelo_datos(conteos), "Colecciones de la base rrhh_micro y su relación por empleado_id.")

    m.seccion("Campos de cada colección")
    m.subtitulo("empleados")
    m.tabla(["Campo", "Tipo", "Regla"], [
        ["nombre", "texto", "Obligatorio; letras y espacios, de 5 a 80 caracteres."],
        ["puesto", "texto", "Obligatorio; de 2 a 60 caracteres."],
        ["departamento", "texto", "Uno de: " + ", ".join(cfg.DEPARTAMENTOS) + "."],
        ["correo", "texto", "Formato válido y único entre empleados."],
        ["telefono", "texto", "10 dígitos (se aceptan espacios y guiones al escribirlo)."],
        ["rfc · nss", "texto", "Opcionales: RFC de 13 caracteres; NSS de 11 dígitos."],
        ["turno", "texto", "Uno de: " + ", ".join(cfg.TURNOS) + "."],
        ["salario_mensual", "número", f"Mayor que 0 y hasta {cfg.SALARIO_MAXIMO:,}."],
        ["fecha_ingreso", "AAAA-MM-DD", "No futura; de ella salen la antigüedad y las vacaciones."],
        ["activo", "booleano", "Falso cuando se da de baja."],
    ], [0.22, 0.16, 0.62], fuerte=(), mono=(0,))
    m.subtitulo("asistencias")
    m.tabla(["Campo", "Tipo", "Regla"], [
        ["empleado_id · fecha", "ObjectId · texto", "Índice único: un registro por persona y día."],
        ["entrada · salida", "HH:MM", "La salida es `null` hasta que se registra."],
        ["turno · retardo_min", "texto · entero", "Turno vigente al entrar y minutos de retardo (0 si llegó a tiempo)."],
        ["minutos_trabajados", "entero", "Diferencia entre salida y entrada."],
        ["nombre · departamento", "texto", "Copia del empleado al momento de entrar."],
    ], [0.27, 0.2, 0.53], fuerte=(), mono=(0,))
    m.subtitulo("permisos")
    m.tabla(["Campo", "Tipo", "Regla"], [
        ["tipo", "texto", "Uno de: " + ", ".join(cfg.TIPOS_PERMISO) + "."],
        ["inicio · fin", "AAAA-MM-DD", f"Hasta {cfg.MAX_DIAS_PERMISO} días naturales; inicio no anterior a "
                                       f"{cfg.DIAS_RETROACTIVOS} días."],
        ["dias", "entero", "Días hábiles (lunes a viernes) dentro del periodo."],
        ["motivo", "texto", f"Opcional, hasta {cfg.LARGO_MOTIVO} caracteres."],
        ["estado", "texto", "Pendiente → Aprobado o Rechazado (una sola vez)."],
        ["creado · resuelto", "fecha y hora", "Cuándo se pidió y cuándo se resolvió."],
    ], [0.22, 0.16, 0.62], fuerte=(), mono=(0,))
    m.p("Los documentos de ejemplo de `datos_demo.py` llevan además `lote: \"demo_manual\"` y los de la carga "
        "masiva `lote: \"carga_masiva_practica22\"`, para poder contarlos o borrarlos sin tocar lo demás.")

    m.seccion("Convivencia con la carga masiva")
    m.p("Los 100,000 documentos de `insertar_100k.py` tienen los campos del formulario original: nombre, "
        "puesto, departamento, correo, teléfono, salario, fecha de ingreso, `activo` y `lote`. No tienen turno, "
        "RFC ni NSS. En lugar de migrar la colección (100,000 escrituras en un clúster gratuito), la aplicación "
        "completa esos valores al leer:")
    m.codigo('''
        def normalizar(empleado: dict) -> dict:
            """Los 100,000 empleados de la carga masiva no tienen turno, RFC ni NSS: se completan aquí."""
            empleado.setdefault("turno", cfg.TURNO_PREDETERMINADO)     # Matutino
            empleado.setdefault("rfc", "")
            empleado.setdefault("nss", "")
            empleado.setdefault("activo", True)
            return empleado
    ''', "rrhh/servicios/empleados.py")
    m.p("Cuando alguien edita a uno de esos empleados, el formulario guarda los campos nuevos y el documento "
        "queda completo. Las pruebas automáticas crean su base con la misma función `crear_empleado` del script "
        "de carga, de modo que cualquier cambio de formato se detectaría ahí.")

    m.seccion("Índices")
    m.p("Ordenar 100,000 documentos por nombre sin índice obliga a MongoDB a leerlos todos y ordenarlos en "
        "memoria, y Atlas limita esa memoria: la página fallaría. Con un índice compuesto `(nombre, _id)` los "
        "documentos ya están en orden y la consulta solo lee los 25 de la página. `_id` desempata los nombres "
        "repetidos para que nadie aparezca en dos páginas.")
    m.tabla(["Colección", "Índice", "Campos", "Lo usa"],
            [[c, f"`{n}`", campos, USO_INDICES.get(n, "")] for c, n, campos in ctx["indices"]],
            [0.15, 0.25, 0.25, 0.35], fuerte=())
    m.p("Todos se definen en `rrhh/indices.py` y se crean con `bash ejecutar.sh indices`. `create_index` no hace "
        "nada si el índice ya existe, así que el comando se puede repetir sin riesgo.")

    m.seccion("Consultas de agregación")
    m.p("Los indicadores se calculan en MongoDB, no en Python. La plantilla y la nómina por departamento salen "
        "de un solo recorrido de la colección con `$group` y `$cond`:")
    m.codigo('''
        filas = list(db.empleados.aggregate([
            {"$group": {
                "_id": "$departamento",
                "total": {"$sum": 1},
                "activos": {"$sum": {"$cond": ["$activo", 1, 0]}},
                "nomina": {"$sum": {"$cond": ["$activo", "$salario_mensual", 0]}},
                "minimo": {"$min": "$salario_mensual"},
                "maximo": {"$max": "$salario_mensual"},
            }},
            {"$sort": {"activos": -1}},
        ]))
    ''', "rrhh/servicios/panel.py · por_departamento()")
    m.tabla(["Indicador", "Cómo se calcula"], [
        ["Antigüedad", "`$switch` compara `fecha_ingreso` (texto ISO) con las fechas límite de cada tramo: las "
                       "fechas AAAA-MM-DD se ordenan igual como texto que como fecha."],
        ["Asistencia del día", "`$match` por fecha y `$group` con `$cond` para contar retardos y jornadas "
                               "completas."],
        ["Reporte por periodo", "Agrupa por fecha (registros, retardos, minutos) y, aparte, por empleado para "
                                "los cinco con más retardos."],
        ["Nómina", "La misma agregación por departamento; la quincena es la mitad del mensual."],
    ], [0.24, 0.76])

    # ------------------------------------------------------------------ 5
    m.capitulo("Reglas del negocio",
               "Vacaciones según la Ley Federal del Trabajo, turnos y retardos, revisión de permisos, bajas y "
               "manejo del tiempo.")
    m.seccion("Vacaciones (LFT, reforma de 2023)")
    m.p("El artículo 76 de la Ley Federal del Trabajo, reformado en 2023, da 12 días al cumplir el primer año y "
        "2 más por cada año hasta llegar a 20 en el quinto; desde el sexto año suma 2 días por cada cinco años de "
        "servicio. La función lo traduce así:")
    m.codigo('''
        def dias_por_ley(anios: int) -> int:
            if anios < 1:
                return 0
            if anios <= 5:
                return 10 + 2 * anios
            return 22 + 2 * ((anios - 6) // 5)
    ''', "rrhh/servicios/empleados.py")
    ley = ctx["ley"]
    m.tabla(["Años cumplidos"] + [str(a) for a, _ in ley], [["Días de vacaciones"] + [str(d) for _, d in ley]],
            [0.22] + [0.78 / len(ley)] * len(ley), derecha=tuple(range(1, len(ley) + 1)))
    m.lista([
        "**Periodo vigente:** de un aniversario de ingreso al siguiente. Solo cuentan las vacaciones que empiezan "
        "dentro del periodo.",
        "**Saldo:** días de ley menos los aprobados y los pendientes. Las solicitudes pendientes ya apartan días "
        "para que no se pidan dos veces.",
        "**Prima vacacional (art. 80):** 25 % del salario de los días de vacaciones; el salario diario es el "
        "mensual entre 30.",
        "**Primer año:** antes del primer aniversario no se pueden pedir vacaciones; la ficha muestra la fecha en "
        "que se tendrá derecho.",
    ])

    m.seccion("Turnos, tolerancia y retardos")
    m.tabla(["Turno", "Entrada", "Salida", "Retardo a partir de"],
            [[nombre, f"{a:%H:%M}", f"{b:%H:%M}",
              f"{(a.hour * 60 + a.minute + cfg.TOLERANCIA_MIN + 1) // 60:02d}:"
              f"{(a.hour * 60 + a.minute + cfg.TOLERANCIA_MIN + 1) % 60:02d}"]
             for nombre, (a, b) in cfg.TURNOS.items()],
            [0.28, 0.24, 0.24, 0.24], derecha=(1, 2, 3))
    m.p(f"Una entrada hasta {cfg.TOLERANCIA_MIN} minutos después del inicio del turno es puntual; desde el minuto "
        f"{cfg.TOLERANCIA_MIN + 1} se guarda el retardo completo (11, 25, 40 minutos). Los empleados de la carga "
        f"masiva usan el turno {cfg.TURNO_PREDETERMINADO.lower()}.")
    m.codigo('''
        doc = documento_entrada(empleado, momento or ahora())
        try:
            db.asistencias.insert_one(doc)
        except DuplicateKeyError:   # el índice único (empleado_id, fecha) impide un segundo registro
            return False, f"{empleado['nombre']} ya registró su entrada hoy."
    ''', "rrhh/servicios/asistencia.py · registrar_entrada()")
    m.p("La regla de «una entrada por día» no depende de revisar antes de insertar (dos clics simultáneos "
        "pasarían la revisión): la impone el índice único y la aplicación solo traduce el error. La salida usa "
        "el mismo principio: `update_one` filtra por `salida: None`, así una segunda salida no cambia nada.")
    m.tabla(["Estado en pantalla", "Condición"], [
        ["Sin registro", "No hay documento del empleado para hoy."],
        ["En turno", "Entró a tiempo y aún no registra su salida."],
        ["Retardo · N min", "Entró tarde y aún no registra su salida."],
        ["Jornada completa", "Registró salida y había llegado a tiempo."],
        ["Completa · N min tarde", "Registró salida, pero su entrada fue con retardo."],
    ], [0.32, 0.68])

    m.seccion("Revisión de permisos")
    m.p("`permisos.validar` revisa la solicitud en este orden y se detiene en lo que el usuario puede corregir. "
        "Cuando algo falla responde con código 422 y vuelve a mostrar el formulario con el mensaje junto al campo.")
    m.dibujo(diagramas.validacion_permiso(), "Revisiones de una solicitud antes de guardarla.")
    m.p("Aprobar y rechazar es una sola operación atómica: el filtro exige que la solicitud siga pendiente. Si dos "
        "personas la atienden al mismo tiempo, la segunda recibe «Esa solicitud ya había sido resuelta».")
    m.codigo('''
        cambio = db.permisos.update_one(
            {"_id": permiso_id, "estado": "Pendiente"},       # solo si nadie la resolvió antes
            {"$set": {"estado": estado, "resuelto": ahora().isoformat(timespec="seconds")}})
        return cambio.modified_count == 1
    ''', "rrhh/servicios/permisos.py · resolver()")

    m.seccion("Bajas y eliminación")
    m.p("**Dar de baja** cambia `activo` a falso: la persona sale del panel, de la asistencia y de la lista de "
        "permisos, pero su expediente y su historial se conservan y se puede reactivar. **Eliminar** borra el "
        "documento y, en el mismo paso, sus asistencias y sus permisos, para no dejar registros huérfanos; el "
        "mensaje de confirmación dice cuántos se borraron.")

    m.seccion("Fecha, hora y días hábiles")
    m.p(f"`ahora()` usa la zona `{cfg.ZONA.key}`, no la del servidor: en la nube el servidor suele estar en UTC "
        "y a las 6 de la tarde ya sería «mañana». Los días hábiles son de lunes a viernes; un permiso de viernes a "
        "lunes cuenta dos días.")
    m.p("Para demostraciones y capturas existe `RRHH_FECHA` (por ejemplo `2026-12-03 17:40`): detiene el reloj "
        "de la aplicación en ese momento y el servidor lo avisa al arrancar. Sin la variable se usa la hora real.")

    # ------------------------------------------------------------------ 6
    m.capitulo("Seguridad",
               "Las defensas de la aplicación: formularios que no se pueden falsificar, una política de contenido "
               "estricta, entradas validadas y secretos fuera del código.")
    m.seccion("Protección CSRF")
    m.p("Sin protección, otra página podría enviar un formulario oculto a `/empleados/<id>/eliminar` aprovechando "
        "la sesión abierta del usuario. Por eso cada sesión recibe un token aleatorio, cada formulario lo incluye "
        "y todo POST sin el token correcto se rechaza con 400 antes de llegar a la ruta.")
    m.codigo('''
        @app.before_request
        def verificar_csrf():
            if request.method == "POST" and not app.config.get("CSRF_DESACTIVADO"):
                enviado = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token", "")
                esperado = session.get("csrf", "")
                if not esperado or not hmac.compare_digest(enviado, esperado):
                    abort(400, description="La página caducó o el formulario no es válido.")
    ''', "rrhh/seguridad.py")
    m.p("`hmac.compare_digest` compara en tiempo constante, para no dar pistas del token por lo que tarda la "
        "comparación. La cookie de sesión es `HttpOnly` y `SameSite=Lax`.")

    m.seccion("Encabezados HTTP")
    m.tabla(["Encabezado", "Valor", "Protege contra"], [
        ["Content-Security-Policy", "`default-src 'self'`; sin scripts ni estilos en línea; `frame-ancestors 'none'`",
         "Inyección de scripts (XSS) y carga de recursos de otros sitios."],
        ["X-Frame-Options", "`DENY`", "Que la aplicación se incruste en otra página (clickjacking)."],
        ["X-Content-Type-Options", "`nosniff`", "Que el navegador interprete un archivo con otro tipo."],
        ["Referrer-Policy", "`same-origin`", "Filtrar direcciones internas a otros sitios."],
        ["Permissions-Policy", "cámara, micrófono y ubicación desactivados", "Uso de sensores sin necesidad."],
        ["Cache-Control", "`no-store` en páginas HTML", "Que datos personales queden en la caché."],
    ], [0.27, 0.4, 0.33])
    m.p("Una prueba recorre todas las páginas y falla si encuentra un atributo `style=` o un `<script>` en línea: "
        "así la política no se rompe sin que nadie lo note.")

    m.seccion("Validación de entradas")
    m.lista([
        "**Identificadores:** un `_id` que no es un ObjectId válido responde 404, nunca un error 500.",
        "**Búsquedas:** el texto se pasa por `re.escape` antes de usarse en `$regex`; caracteres como `.*` o `(` "
        "se buscan literalmente y no pueden armar expresiones costosas.",
        "**Formularios:** cada campo tiene su regla (sección 4.2) y los valores fuera de lista (departamento, "
        "turno, tipo de permiso) se rechazan aunque se manipule el HTML.",
        f"**Tamaños:** el cuerpo de una petición se limita a 64 KB, el motivo a {cfg.LARGO_MOTIVO} caracteres y "
        f"el reporte de asistencia a {cfg.MAX_DIAS_REPORTE} días para no recorrer años de registros.",
        "**Salida:** Jinja escapa todo el texto; un nombre con `<script>` se muestra como texto.",
    ])

    m.seccion("Secretos y configuración")
    m.p("Las credenciales viven en `.env`, que `.gitignore` excluye del repositorio; `.env.example` muestra el "
        "formato sin datos reales. Si `SECRET_KEY` falta o es la de ejemplo, la aplicación genera una clave "
        "aleatoria al arrancar y lo registra en el log. El modo de depuración de Flask está apagado y solo se "
        "enciende con `RRHH_DEBUG=1`; el servidor escucha en `127.0.0.1` salvo que `RRHH_HOST` diga otra cosa.")
    m.nota("El servidor de desarrollo de Flask es adecuado para la práctica y para una red local. Para publicarlo "
           "en internet conviene ponerlo detrás de un servidor WSGI (gunicorn o waitress) con HTTPS y agregar "
           "inicio de sesión: hoy cualquiera que abra la dirección puede usarlo.", "seguridad")

    # ------------------------------------------------------------------ 7
    m.capitulo("Carga masiva y datos de ejemplo",
               "El script original de 100,000 empleados, los datos de ejemplo para asistencia y permisos, y el "
               "espacio que ocupan en el clúster.")
    m.seccion("insertar_100k.py")
    m.p("El script es el de la entrega original y no se modificó. Genera empleados con nombres, puestos y "
        "salarios coherentes por departamento, un correo único (lleva el número del documento), un teléfono de 10 "
        "dígitos, una fecha de ingreso de los últimos diez años y `activo` en el 90 % de los casos.")
    m.lista([
        "**No duplica:** si ya hay documentos del lote `carga_masiva_practica22`, no inserta nada.",
        "**Cuida el espacio:** suma datos e índices de todas las bases del clúster y se detiene si la carga "
        "pasaría de 400 MB (el plan M0 bloquea escrituras al llegar a 512 MB).",
        "**Inserta en bloques:** 5,000 documentos por `insert_many(ordered=False)`, es decir, 20 viajes a Atlas "
        "en lugar de 100,000.",
        "**Comprueba:** al final cuenta los documentos del lote en Atlas y muestra uno de ejemplo.",
    ])
    m.codigo('''
        while insertados < cantidad:
            n = min(TAMANO_BLOQUE, cantidad - insertados)
            bloque = [crear_empleado(insertados + k) for k in range(n)]
            resultado = empleados.insert_many(bloque, ordered=False)
            insertados += len(resultado.inserted_ids)
            print(f"  {insertados:>7,} / {cantidad:,}")
    ''', "insertar_100k.py")
    m.p("El script importa `get_db` desde `db.py`. Para no tocarlo, ese archivo de la raíz quedó como un puente de "
        "una línea hacia `rrhh/db.py`, que tiene la conexión nueva.")

    m.seccion("datos_demo.py")
    m.p("Con solo empleados, las pantallas de asistencia, permisos y reportes estarían vacías. `datos_demo.py` "
        "toma a los primeros 120 empleados activos por nombre (los que aparecen en las primeras páginas) y crea:")
    m.lista([
        "27 solicitudes de vacaciones, permisos e incapacidades en los tres estados, validadas con las mismas "
        "reglas de la aplicación;",
        "las asistencias de los últimos 15 días hábiles y de hoy, con 5 % de ausencias, alrededor de 8 % de "
        "retardos y sin registros en los días cubiertos por un permiso aprobado.",
    ])
    m.p("Todo lleva `lote: \"demo_manual\"`. Se puede ejecutar dos veces (el índice único descarta lo repetido) y "
        "`bash ejecutar.sh demo --borrar` quita solo esos documentos.")

    m.seccion("Estado del clúster")
    if atlas:
        col = atlas["colecciones"]
        m.tabla(["Dato", "Valor"], [
            ["Base", f"`{atlas['base']}` en MongoDB {atlas.get('version') or ''}"],
            ["empleados", f"{col['empleados']:,} documentos ({atlas['carga']:,} del lote de la carga masiva)"],
            ["asistencias", f"{col['asistencias']:,} documentos ({atlas['demo']['asistencias']:,} de ejemplo)"],
            ["permisos", f"{col['permisos']:,} documentos ({atlas['demo']['permisos']:,} de ejemplo)"],
            ["Índices", f"{len(atlas['indices']) - atlas['faltan_indices']} de {len(atlas['indices'])} creados"],
            ["Espacio del clúster", f"{atlas['espacio_mb']:,.1f} MB de {atlas['limite_mb']} MB (datos + índices)"
             if atlas.get("espacio_mb") is not None else "no disponible"],
        ], [0.3, 0.7])
        m.p(f"Cifras leídas de Atlas al generar este manual ({ctx['fecha_generacion']}). La pestaña **Reportes → "
            "Base de datos en Atlas** las muestra en vivo.")
    else:
        m.p("Este manual se generó sin conexión a Atlas. La pestaña **Reportes → Base de datos en Atlas** muestra "
            "los conteos, los índices y el espacio usado en vivo.")

    # ------------------------------------------------------------------ 8
    m.capitulo("Pruebas automáticas",
               "Cómo se prueba la aplicación sin internet y qué queda cubierto.")
    m.seccion("Estrategia")
    m.p("Las pruebas usan **mongomock**, una imitación de MongoDB en memoria, a través de `crear_app(db=...)`. "
        "No necesitan Atlas ni internet y terminan en un par de segundos. La base de prueba se llena con "
        "`insertar_100k.crear_empleado`, la misma función de la carga masiva, más dos empleados conocidos: "
        "uno con tres años de antigüedad y otro con cuatro meses.")
    m.p("La fecha de las pruebas está fija (jueves 3 de diciembre de 2026) y los servicios reciben `hoy` como "
        "parámetro, así los resultados no cambian según el día en que se ejecutan.")

    m.seccion("Qué cubren")
    m.tabla(["Clase", "Pruebas", "Qué verifica"],
            [[f"`{clase}`", str(len(pruebas)), PRUEBAS.get(clase, "")] for clase, pruebas in ctx["pruebas"].items()],
            [0.24, 0.1, 0.66], derecha=(1,), fuerte=())
    m.p("Algunos casos que vale la pena destacar:")
    m.lista([
        "los días de vacaciones de 0 a 31 años coinciden con la tabla de la ley;",
        "una entrada a las 9:10 es puntual y a las 9:11 tiene 11 minutos de retardo;",
        "un permiso que se cruza con otro se rechaza y una solicitud aprobada no se puede rechazar después;",
        "eliminar a un empleado borra también su asistencia y sus permisos;",
        "un POST sin token o con un token distinto no cambia nada en la base;",
        "sin credenciales de Atlas, la página principal responde 503 con instrucciones.",
    ])

    m.seccion("Cómo ejecutarlas")
    m.codigo(f'''
        $ bash ejecutar.sh pruebas
        {"." * ctx["total_pruebas"]}
        ----------------------------------------------------------------------
        Ran {ctx["total_pruebas"]} tests in 1.4s

        OK
    ''')

    # ------------------------------------------------------------------ 9
    m.capitulo("Instalación y operación",
               "Lo necesario para poner a funcionar el sistema en otro equipo y resolver los problemas más "
               "comunes.")
    m.seccion("Requisitos")
    m.lista([
        "Python 3.10 o posterior (probado con 3.12) y `pip`.",
        "Un clúster de MongoDB Atlas (el gratuito M0 alcanza) con un usuario de base de datos y la IP del equipo "
        "autorizada en **Network Access**.",
        "Para regenerar las capturas del manual: Node.js 22 o posterior y Chrome o Edge.",
    ])
    m.seccion("Pasos de instalación")
    m.pasos([
        "Crear el entorno e instalar dependencias: `python3 -m venv .venv` y `.venv/bin/pip install -r "
        "requirements.txt`.",
        "Copiar `.env.example` como `.env` y escribir usuario, contraseña y clúster de Atlas.",
        "Crear los índices: `bash ejecutar.sh indices`.",
        "Si la colección está vacía, cargar los empleados: `bash ejecutar.sh carga` (100,000 por omisión).",
        "Opcional: `bash ejecutar.sh demo` para tener asistencias y permisos de ejemplo.",
        "Arrancar: `bash ejecutar.sh web` y abrir http://127.0.0.1:5000.",
    ])
    m.seccion("Variables de entorno")
    m.definiciones([
        ("`MONGO_USER`, `MONGO_PASSWORD`, `MONGO_CLUSTER`", "Credenciales y dirección del clúster (obligatorias si "
                                                            "no se usa `MONGODB_URI`)."),
        ("`MONGODB_URI`", "Cadena `mongodb+srv://` completa, en lugar de las tres anteriores."),
        ("`RRHH_DB`", f"Nombre de la base (por omisión `{cfg.BASE_PREDETERMINADA}`)."),
        ("`SECRET_KEY`", "Clave para firmar la sesión; si falta, se genera una al arrancar."),
        ("`RRHH_HOST`, `RRHH_PUERTO`", "Dirección y puerto del servidor (`127.0.0.1:5000`)."),
        ("`RRHH_ZONA`", f"Zona horaria de la empresa (`{cfg.ZONA.key}`)."),
        ("`RRHH_FECHA`", "Reloj detenido para demostraciones, por ejemplo `2026-12-03 17:40`."),
        ("`RRHH_DEBUG`", "`1` activa el modo de depuración de Flask (nunca en producción)."),
        ("`RRHH_PYTHON`", "Intérprete que debe usar `ejecutar.sh`."),
    ], 0.36)
    m.seccion("Comandos")
    m.tabla(["Comando", "Qué hace"], [
        ["`bash ejecutar.sh web`", "Servidor en http://127.0.0.1:5000."],
        ["`bash ejecutar.sh indices`", "Crea los índices de las tres colecciones."],
        ["`bash ejecutar.sh carga [N]`", "Ejecuta `insertar_100k.py` (100,000 o N empleados)."],
        ["`bash ejecutar.sh demo [--borrar]`", "Crea o borra los datos de ejemplo (lote `demo_manual`)."],
        ["`bash ejecutar.sh pruebas`", f"Las {ctx['total_pruebas']} pruebas con mongomock."],
        ["`bash ejecutar.sh manuales`", "Regenera estos dos PDF (también `tecnico` o `usuario`)."],
        ["`node docs/capturar_pantallas.mjs`", "Vuelve a tomar las capturas del manual de usuario."],
    ], [0.42, 0.58], fuerte=())
    m.seccion("Solución de problemas")
    m.tabla(["Síntoma", "Causa probable", "Qué hacer"], [
        ["Página «Falta configurar MongoDB Atlas»", "No hay `.env` o le faltan variables.",
         "Copiar `.env.example` como `.env` y llenarlo."],
        ["Página «No se pudo consultar MongoDB Atlas»", "Sin internet o IP no autorizada.",
         "Revisar la conexión y agregar la IP en Network Access."],
        ["«La página caducó o el formulario no es válido»", "La sesión se reinició (el servidor arrancó de nuevo "
                                                           "sin `SECRET_KEY`).", "Recargar la página; definir "
                                                                                  "`SECRET_KEY` en el `.env`."],
        ["La lista de empleados tarda o falla", "Faltan índices.", "`bash ejecutar.sh indices`."],
        ["`insertar_100k.py` no inserta nada", "El lote ya existe o el clúster pasaría de 400 MB.",
         "Es el comportamiento esperado; revisar el mensaje del script."],
        ["Asistencia de hoy vacía", "Es temprano o se usó otra fecha.", "Registrar entradas o quitar `RRHH_FECHA`."],
    ], [0.32, 0.32, 0.36])
