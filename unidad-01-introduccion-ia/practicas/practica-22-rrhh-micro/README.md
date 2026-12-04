# RRHH Micro 2.0 — recursos humanos para microempresas

Aplicación web en Flask con MongoDB Atlas para llevar el expediente del personal, la asistencia
diaria, los permisos y vacaciones, y los reportes de cada quincena. Trabaja sobre la colección de
**100,000 empleados** que crea `insertar_100k.py` (el script original de la práctica, sin cambios).

| Sección | Qué hace |
|---|---|
| **Panel** | Plantilla activa, asistencia y puntualidad del día, permisos pendientes, nómina mensual y antigüedad. |
| **Empleados** | Alta, edición, baja, reactivación y eliminación; búsqueda paginada; ficha con saldo de vacaciones. |
| **Asistencia** | Entrada y salida con un clic; retardo según el turno y la tolerancia; resumen del día. |
| **Permisos** | Vacaciones, permisos e incapacidades en días hábiles; revisa traslapes y saldo; aprobar o rechazar. |
| **Reportes** | Asistencia por periodo, nómina por departamento, estado de la base en Atlas y descargas CSV. |

## Puesta en marcha

Requisitos: Python 3.10 o posterior y un clúster de MongoDB Atlas (el gratuito M0 alcanza) con la IP
del equipo autorizada en *Network Access*.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt     # Windows: .venv\Scripts\pip install -r requirements.txt
cp .env.example .env                          # y escribir usuario, contraseña y clúster de Atlas
bash ejecutar.sh indices                      # una vez
bash ejecutar.sh carga                        # solo si la colección empleados está vacía
bash ejecutar.sh demo                         # opcional: asistencias y permisos de ejemplo
bash ejecutar.sh web                          # http://127.0.0.1:5000
```

Sin bash (por ejemplo en la terminal de VS Code en Windows) funciona igual con `python app.py`,
`python crear_indices.py`, `python insertar_100k.py` y `python datos_demo.py`.

## Comandos

| Comando | Qué hace |
|---|---|
| `bash ejecutar.sh web` | Servidor en http://127.0.0.1:5000. |
| `bash ejecutar.sh indices` | Crea los 9 índices de `empleados`, `asistencias` y `permisos`. |
| `bash ejecutar.sh carga [N]` | Ejecuta `insertar_100k.py` (100,000 empleados o N; lote `carga_masiva_practica22`). |
| `bash ejecutar.sh demo [--borrar]` | Crea o borra los datos de ejemplo (lote `demo_manual`). |
| `bash ejecutar.sh pruebas` | Las 31 pruebas automáticas, con mongomock y sin internet. |
| `bash ejecutar.sh manuales [tecnico\|usuario]` | Regenera los manuales en PDF. |
| `node docs/capturar_pantallas.mjs` | Vuelve a tomar las capturas del manual de usuario (servidor encendido). |

El script usa `RRHH_PYTHON` si está definida; si no, el `.venv` de la práctica o el del repositorio.

## Configuración

Las credenciales van en `.env` (ignorado por git; la plantilla es `.env.example`). Variables útiles:

| Variable | Para qué |
|---|---|
| `MONGO_USER`, `MONGO_PASSWORD`, `MONGO_CLUSTER` | Conexión a Atlas (o `MONGODB_URI` con la cadena completa). |
| `RRHH_DB` | Nombre de la base; por omisión `rrhh_micro`. |
| `SECRET_KEY` | Firma de la sesión; si falta, se genera una al arrancar. |
| `RRHH_HOST`, `RRHH_PUERTO` | Dirección y puerto del servidor (`127.0.0.1:5000`). |
| `RRHH_ZONA` | Zona horaria de la empresa (`America/Mexico_City`). |
| `RRHH_FECHA` | Reloj detenido para demostraciones y capturas, por ejemplo `RRHH_FECHA="2026-12-03 17:40"`. |
| `RRHH_DEBUG` | `1` activa el modo de depuración de Flask (nunca en producción). |

Turnos, tolerancia, departamentos, tipos de permiso y límites están en `rrhh/config.py`.

## Estructura

```
practica-22-rrhh-micro/
├── app.py                arranca el servidor con crear_app()
├── insertar_100k.py      carga masiva original de 100,000 empleados (sin cambios)
├── db.py                 puente: insertar_100k.py importa get_db desde aquí
├── crear_indices.py      crea los índices definidos en rrhh/indices.py
├── datos_demo.py         asistencias y permisos de ejemplo
├── ejecutar.sh           atajos: web · indices · carga · demo · pruebas · manuales
├── rrhh/
│   ├── __init__.py       crear_app(): configuración, seguridad, errores y blueprints
│   ├── config.py         reglas del negocio y variables de entorno
│   ├── db.py             .env, cadena de conexión y un solo MongoClient
│   ├── indices.py        índices que necesitan las consultas
│   ├── seguridad.py      clave de sesión, CSRF y encabezados HTTP
│   ├── utilidades.py     fechas en la zona de la empresa, días hábiles, paginación
│   ├── servicios/        lógica sin Flask: empleados, asistencia, permisos, panel, sistema
│   ├── web/              un blueprint por sección y los filtros de Jinja
│   ├── templates/        base, macros y una plantilla por pantalla
│   └── static/           estilos.css, app.js y logo.svg
├── tests/                31 pruebas (servicios y web)
└── docs/
    ├── Manual_Tecnico.pdf
    ├── Manual_Usuario.pdf
    ├── generar_manuales.py   y el paquete manual/ (estilo, diagramas, contenido)
    ├── capturar_pantallas.mjs
    └── capturas/
```

## Qué cambió respecto a la versión original

- **Estructura.** El `app.py` de 237 líneas pasó a un paquete con fábrica de aplicación, cinco
  blueprints y servicios que no dependen de Flask. La conexión a Atlas se abre al primer uso.
- **Seguridad.** Token CSRF en cada POST, política de seguridad de contenido estricta (sin estilos ni
  scripts en línea), encabezados HTTP, clave de sesión aleatoria y depuración apagada.
- **Validación.** Cada campo se revisa con un mensaje claro y el formulario conserva lo escrito.
- **Reglas del negocio.** Días de vacaciones según la LFT (reforma 2023) con saldo y prima, turnos con
  tolerancia y retardo en minutos, permisos en días hábiles sin traslapes, una sola entrada por día.
- **Interfaz.** Panel con gráficas SVG generadas en el servidor, búsqueda y filtros en la URL,
  paginación, ficha del empleado, reportes con CSV y diseño adaptable al celular.
- **Datos.** Convive con los documentos de la carga masiva tal como los crea `insertar_100k.py`;
  9 índices (el de asistencia es único por empleado y día).
- **Pruebas y documentación.** 31 pruebas con mongomock y dos manuales en PDF generados desde el código.

## Datos que el sistema escribe en Atlas

| Lote | Origen | Cómo quitarlo |
|---|---|---|
| `carga_masiva_practica22` | `insertar_100k.py` (100,000 empleados) | `db.empleados.delete_many({"lote": "carga_masiva_practica22"})`, como indica el script. |
| `demo_manual` | `datos_demo.py` (asistencias y permisos de ejemplo) | `bash ejecutar.sh demo --borrar` |

Lo que se registra desde la aplicación no lleva lote. Los índices se crean con `bash ejecutar.sh indices`.

## Pruebas

```bash
bash ejecutar.sh pruebas          # o: python -m unittest discover -s tests -t .
```

Usan una base mongomock en memoria con la fecha fija (jueves 3 de diciembre de 2026), así que no
necesitan Atlas ni internet y dan el mismo resultado cualquier día.

## Documentación

- `docs/Manual_Tecnico.pdf`: arquitectura, módulos y rutas, modelo de datos, reglas del negocio,
  seguridad, carga masiva, pruebas e instalación.
- `docs/Manual_Usuario.pdf`: guía de cada pantalla con capturas, uso desde el celular, mensajes,
  preguntas frecuentes y glosario.

Los dos se generan con `bash ejecutar.sh manuales`. Las rutas, los índices, la tabla de vacaciones y
la lista de pruebas se leen del código, y los conteos de Atlas se consultan en vivo
(`RRHH_SIN_ATLAS=1` los omite). Las capturas salen de `node docs/capturar_pantallas.mjs`, que usa
Chrome o Edge sin ventana; conviene arrancar el servidor con `RRHH_FECHA` para que las fechas
coincidan con el texto del manual.

## Fuera del alcance

Inicio de sesión con roles (dueño, encargado, empleado) y la publicación en un servidor quedan como
siguiente paso: hoy la aplicación está pensada para usarse en el equipo de la empresa o en su red local.
