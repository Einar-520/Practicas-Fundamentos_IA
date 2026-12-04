"""Contenido del manual de usuario de RRHH Micro."""
from __future__ import annotations

from . import diagramas
from .estilo import ACENTO, ACENTO_OSCURO, TINTA

ARCHIVO = "Manual_Usuario.pdf"


def portada(ctx) -> dict:
    return {"titulo": "Manual de usuario", "antetitulo": "GUÍA PARA EL DÍA A DÍA",
            "subtitulo": "Cómo llevar personal, asistencia, permisos y reportes con RRHH Micro",
            "subtitulo_lineas": ["Cómo llevar personal, asistencia,", "permisos y reportes paso a paso"],
            "cifras": [("5", "secciones en la\nbarra superior"), ("13", "pantallas\nexplicadas"),
                       (f"{ctx['cfg'].TOLERANCIA_MIN} min", "de tolerancia\npara la entrada"),
                       ("CSV", "reportes listos\npara Excel")],
            "color": ACENTO, "color_2": TINTA, "banda": ACENTO_OSCURO, "version": ctx["cfg"].VERSION,
            "fecha": ctx["fecha"],
            "indice_nota": "Cada capítulo corresponde a una sección de la barra superior. Los pasos numerados "
                           "se pueden seguir con la aplicación abierta."}


def construir(m, ctx):
    cfg = ctx["cfg"]
    turnos = list(cfg.TURNOS.items())

    # ------------------------------------------------------------------ 1
    m.capitulo("Antes de empezar",
               "Qué es RRHH Micro, cómo se abre y cómo está organizada la pantalla.")
    m.seccion("Para quién es")
    m.p("RRHH Micro está pensado para quien lleva el personal de un negocio pequeño: la dueña de la tienda, el "
        "encargado de recursos humanos o la persona de administración que además toma la asistencia. Con él "
        "puedes:")
    m.lista([
        "tener en un solo lugar los datos de cada empleado, su puesto, su salario y su antigüedad;",
        "registrar la entrada y la salida de cada día y saber quién llegó tarde;",
        "pedir, aprobar o rechazar vacaciones, permisos e incapacidades sin hacer cuentas a mano;",
        "consultar la nómina por departamento y descargar reportes para Excel.",
    ])
    m.seccion("Abrir la aplicación")
    m.p("La persona que instaló el sistema arranca el servidor; después basta con un navegador (Chrome, Edge, "
        "Firefox o Safari, también en el celular):")
    m.pasos([
        "Abre el navegador y escribe la dirección **http://127.0.0.1:5000** (o la que te hayan indicado).",
        "Aparece el **Panel general** con la fecha de hoy en la esquina superior derecha.",
        "Si en lugar del panel ves «Falta configurar MongoDB Atlas» o «No se pudo consultar MongoDB Atlas», "
        "avisa a quien instaló el sistema: falta la conexión con la base de datos (capítulo 8).",
    ])
    m.nota("No necesitas usuario ni contraseña. Por lo mismo, no compartas la dirección fuera de tu negocio.",
           "importante")
    m.seccion("Cómo está organizada la pantalla")
    m.p("Arriba está la barra de navegación con las cinco secciones. La sección en la que estás se marca en "
        "color terracota. Debajo aparece el título de la página y, a la derecha, sus botones.")
    m.dibujo(diagramas.mapa_aplicacion(), "Las cinco secciones de la barra superior y lo que encuentras en cada una.")
    m.p("Los colores se repiten en toda la aplicación y te ayudan a leer rápido:")
    m.tabla(["Color", "Significa", "Ejemplos"], [
        ["Verde", "Todo en orden o acción de aprobar", "Activo · Jornada completa · Aprobado · botón Entrada"],
        ["Ámbar", "Requiere atención", "Retardo · Completa con retardo · Pendiente"],
        ["Azul", "En curso", "En turno"],
        ["Rojo", "Rechazo o error", "Rechazado · campo con error · botón Eliminar"],
        ["Gris", "Sin datos o inactivo", "Sin registro · Baja"],
    ], [0.14, 0.34, 0.52])
    m.p("Cada empleado tiene un círculo con sus iniciales; el color del círculo indica su departamento y es el "
        "mismo en todas las pantallas y gráficas.")

    # ------------------------------------------------------------------ 2
    m.capitulo("Panel general",
               "La primera pantalla resume cómo está tu empresa hoy. Sirve para revisar de un vistazo antes de "
               "empezar el día.")
    m.figura("01_panel.jpg", "Indicadores del día, plantilla por departamento y puntualidad de hoy.")
    m.seccion("Los cuatro indicadores")
    m.tabla(["Indicador", "Qué muestra"], [
        ["Empleados activos", "Cuántas personas trabajan hoy contigo; abajo, el total registrado y cuántas bajas."],
        ["Asistencia de hoy", "Cuántos registraron su entrada, cuántos con retardo y cuántas jornadas completas."],
        ["Permisos pendientes", "Solicitudes que esperan tu respuesta y ausencias aprobadas para hoy."],
        ["Nómina mensual", "Suma de los salarios de los activos. Las cantidades de millones se abrevian "
                           "($1,296.9 M); acerca el puntero para ver la cifra exacta."],
    ], [0.26, 0.74])
    m.p("Arriba a la derecha tienes dos atajos: **Tomar asistencia** te lleva a la lista del día y **Nuevo "
        "empleado** abre el formulario de alta.")
    m.seccion("Gráficas")
    m.figura("02_panel_graficas.jpg", "Antigüedad de la plantilla y solicitudes por atender.")
    m.lista([
        "**Plantilla por departamento:** una barra por área con sus empleados activos y lo que cuesta al mes. "
        "**Ver nómina →** abre el reporte completo.",
        "**Asistencia de hoy:** el anillo muestra qué porcentaje de quienes ya llegaron lo hizo a tiempo (verde) "
        "y con retardo (ámbar). Debajo se cuenta quién no ha registrado entrada y quién tiene permiso hoy.",
        "**Antigüedad de la plantilla:** cuántas personas llevan menos de un año, de 1 a 3, de 3 a 5, de 5 a 10 y "
        "más de 10 años.",
        "**Solicitudes por atender:** las cinco más antiguas que siguen pendientes; el nombre abre la ficha y "
        "**Ver todas →** lleva a Permisos.",
    ])

    # ------------------------------------------------------------------ 3
    m.capitulo("Empleados",
               "Buscar a una persona, consultar su ficha, registrar a alguien nuevo y manejar bajas.")
    m.seccion("Buscar y filtrar")
    m.figura("03_empleados.jpg", "Lista filtrada por departamento (Ventas) y estado (Activos).")
    m.pasos([
        "En **Buscar** escribe parte del nombre, del puesto o del correo; por ejemplo «aguilar» o «contador».",
        "Elige un **Departamento** y un **Estado** (Todos, Activos o Bajas). La lista se actualiza al elegir.",
        "Pulsa **Buscar** para aplicar el texto. **Limpiar** quita todos los filtros.",
    ])
    m.p("Cada fila muestra a la persona con su puesto y departamento, su contacto, la antigüedad (y desde cuándo), "
        "el salario mensual con su turno y el estado. A la derecha están **Ficha** y **Dar de baja** (o "
        "**Reactivar** si ya estaba de baja).")
    m.seccion("Moverte entre páginas")
    m.p(f"La lista muestra {cfg.POR_PAGINA} personas por página, ordenadas por nombre. Al final verás cuántas hay "
        "en total y los números de página.")
    m.figura("04_empleados_paginacion.jpg", "Final de la lista: rango mostrado y botones de página.")
    m.nota("Con muchos empleados es más rápido buscar que pasar páginas: escribe dos apellidos o el correo y la "
           "lista se reduce a unas cuantas filas.", "consejo")
    m.seccion("La ficha del empleado")
    m.figura("05_ficha.jpg", "Encabezado de la ficha y sus tres tarjetas.")
    m.lista([
        "**Encabezado:** nombre, puesto, departamento, antigüedad y etiquetas de estado y turno. Desde aquí puedes "
        "**Editar datos** o **Solicitar permiso** (abre Permisos con la persona ya elegida).",
        "**Contacto e identificación:** correo, teléfono, RFC y NSS. «Sin capturar» indica que el dato falta.",
        "**Puesto y salario:** fecha de ingreso, salario mensual, diario (mensual entre 30) y de la quincena.",
        "**Vacaciones:** días disponibles del periodo actual, la barra de días usados, el periodo (de un "
        "aniversario al siguiente), días tomados, por aprobar y la prima vacacional.",
    ])
    m.figura("06_ficha_historial.jpg", "Asistencia reciente, historial de permisos y opciones de baja.")
    m.p("Más abajo están los últimos diez registros de asistencia, las solicitudes de la persona y la zona para "
        "darla de baja o eliminarla.")

    m.seccion("Registrar a un empleado")
    m.pasos([
        "Pulsa **Nuevo empleado** (en el panel o en la lista).",
        "Llena **Datos personales**: nombre completo y, si los tienes, correo, teléfono, RFC y NSS.",
        "Llena **Puesto y salario**: puesto, departamento, turno, salario mensual y fecha de ingreso.",
        "Pulsa **Registrar empleado**. Si todo está bien, se abre su ficha con el mensaje de confirmación.",
    ])
    m.p("Si algún dato no es válido, nada se guarda: arriba aparece cuántos campos revisar y cada uno se marca "
        "en rojo con la explicación. Lo que ya escribiste se conserva.")
    m.figura("07_formulario_errores.jpg", "Formulario con cuatro campos por corregir.")
    m.tabla(["Campo", "Lo que se pide"], [
        ["Nombre completo *", "Solo letras y espacios, de 5 a 80 caracteres."],
        ["Correo", "Formato válido (ana@empresa.mx) y que no lo use otro empleado."],
        ["Teléfono", "10 dígitos; puedes escribirlo con espacios."],
        ["RFC", "Opcional; 13 caracteres: 4 letras, 6 dígitos y 3 de homoclave."],
        ["NSS (IMSS)", "Opcional; 11 dígitos."],
        ["Puesto *", "De 2 a 60 caracteres."],
        ["Departamento * y Turno *", "Elegir de la lista."],
        ["Salario mensual *", f"Mayor que 0 y hasta {cfg.SALARIO_MAXIMO:,}."],
        ["Fecha de ingreso *", "No puede ser futura. De ella salen la antigüedad y las vacaciones."],
    ], [0.32, 0.68])
    m.p("Para corregir datos más adelante, abre la ficha y pulsa **Editar datos**: el formulario es el mismo y "
        "aplica las mismas reglas.")

    m.seccion("Dar de baja, reactivar o eliminar")
    m.tabla(["Acción", "Qué pasa", "¿Se puede deshacer?"], [
        ["Dar de baja", "La persona deja de aparecer en el panel, la asistencia y los permisos. Su historial se "
                        "conserva.", "Sí, con **Reactivar**."],
        ["Reactivar", "Vuelve a estar activa con todos sus datos.", "Sí, dándola de baja otra vez."],
        ["Eliminar", "Borra a la persona, su asistencia y sus permisos.", "**No.**"],
    ], [0.18, 0.56, 0.26])
    m.nota("Antes de dar de baja o eliminar, la aplicación pide confirmación. Usa **Eliminar** solo para "
           "registros capturados por error; para alguien que dejó de trabajar, usa **Dar de baja**.", "importante")

    # ------------------------------------------------------------------ 4
    m.capitulo("Asistencia",
               "Registrar entradas y salidas, saber quién llegó tarde y leer el resumen del día.")
    m.figura("08_asistencia.jpg", "Asistencia del día con el resumen en cifras.")
    m.seccion("Registrar la entrada y la salida")
    m.pasos([
        "Abre **Asistencia**. El título es la fecha de hoy.",
        "Busca a la persona por nombre o puesto, o filtra por departamento.",
        "Cuando llegue, pulsa el botón verde **Entrada**. Se guarda la hora en ese momento.",
        "Cuando se vaya, pulsa **Salida**. Se calcula el tiempo trabajado y la fila muestra «Registrado».",
    ])
    m.p("Cada persona puede tener un solo registro por día. Si alguien pulsa **Entrada** dos veces, el segundo "
        "intento solo muestra «ya registró su entrada hoy». Las personas dadas de baja no aparecen en la lista.")
    m.seccion("Turnos, tolerancia y retardos")
    m.tabla(["Turno", "Entrada", "Salida"], [[n, f"{a:%H:%M}", f"{b:%H:%M}"] for n, (a, b) in turnos],
            [0.4, 0.3, 0.3], derecha=(1, 2))
    m.p(f"Hay **{cfg.TOLERANCIA_MIN} minutos de tolerancia**: en el turno matutino, entrar a las 9:10 es puntual y "
        "a las 9:11 cuenta como 11 minutos de retardo. El turno se elige en el formulario del empleado; quien no "
        "tiene turno capturado usa el matutino.")
    m.dibujo(diagramas.estados_asistencia(cfg.TOLERANCIA_MIN), "Cómo cambia la columna Estado durante el día.")
    m.seccion("El resumen del día")
    m.p("La franja de cifras sobre la tabla cuenta, para toda la empresa: quiénes **registraron entrada**, "
        "cuántos llegaron **a tiempo** y **con retardo**, cuántos **siguen en turno** (sin salida), las **jornadas "
        "completas** y cuántos activos están **sin registro**. Al lado del título, **Reporte por periodo** abre "
        "el reporte de varios días.")

    # ------------------------------------------------------------------ 5
    m.capitulo("Permisos y vacaciones",
               "Pedir vacaciones, permisos e incapacidades, revisar el saldo de cada persona y responder las "
               "solicitudes.")
    m.figura("09_permisos.jpg", "Formulario con el saldo de vacaciones y la lista de solicitudes pendientes.")
    m.seccion("Registrar una solicitud")
    m.pasos([
        "En **1. Busca al empleado** escribe parte del nombre y pulsa la lupa.",
        "En **2. Empleado** elige a la persona. Si pides vacaciones, aparece cuántos días le quedan.",
        "En **3. Tipo** elige Vacaciones, Permiso o Incapacidad.",
        "Indica las fechas **Del** y **Al** (el mismo día si es solo uno) y, si quieres, el motivo.",
        "Pulsa **Registrar solicitud**. Queda como **Pendiente** y aparece en el panel.",
    ])
    m.p("Los días se cuentan en **días hábiles** (de lunes a viernes): pedir del viernes al lunes son dos días. "
        "Antes de guardar, la aplicación revisa que:")
    m.lista([
        "la fecha de fin no sea anterior a la de inicio y el periodo tenga al menos un día hábil;",
        f"la solicitud no dure más de {cfg.MAX_DIAS_PERMISO} días ni empiece hace más de {cfg.DIAS_RETROACTIVOS} "
        "(así se pueden registrar incapacidades que llegan tarde);",
        "no se cruce con otra solicitud pendiente o aprobada de la misma persona;",
        "si son vacaciones, la persona ya haya cumplido un año y le alcancen los días.",
    ])
    m.seccion("¿Cuántos días de vacaciones le tocan?")
    m.p("La aplicación usa la Ley Federal del Trabajo vigente (reforma de 2023). Los días se renuevan en cada "
        "aniversario de ingreso; las solicitudes pendientes ya apartan días del saldo.")
    ley = ctx["ley"]
    m.tabla(["Años cumplidos"] + [a for a, _ in ley], [["Días"] + [str(d) for _, d in ley]],
            [0.2] + [0.8 / len(ley)] * len(ley), derecha=tuple(range(1, len(ley) + 1)))
    m.p("La ficha de cada persona muestra además la **prima vacacional**: el 25 % del salario de sus días de "
        "vacaciones.")
    m.seccion("Aprobar o rechazar")
    m.p("En la lista de la derecha, las pestañas **Todas**, **Pendientes**, **Aprobadas** y **Rechazadas** "
        "filtran las solicitudes y muestran cuántas hay de cada una. El buscador encuentra por nombre o motivo.")
    m.p("Pulsa **Aprobar** o **Rechazar** en la fila; para rechazar se pide confirmación. Las vacaciones "
        "aprobadas se descuentan del saldo y, en las fechas del permiso, la persona aparece en el panel como "
        "«con permiso».")
    m.dibujo(diagramas.ciclo_permiso(), "Una solicitud se responde una sola vez.")

    # ------------------------------------------------------------------ 6
    m.capitulo("Reportes",
               "Asistencia de varios días, nómina por departamento, el estado de la base de datos y las "
               "descargas para Excel.")
    m.seccion("Asistencia por periodo")
    m.figura("10_reporte_asistencia.jpg", "Reporte de las últimas dos semanas con los cinco empleados con más retardos.")
    m.pasos([
        "Abre **Reportes**. Por omisión muestra los últimos 14 días.",
        f"Cambia **Desde**, **Hasta** y, si quieres, el **Departamento** (el rango máximo es de {cfg.MAX_DIAS_REPORTE} "
        "días).",
        "Pulsa **Ver reporte**. Arriba verás los registros, el porcentaje de puntualidad, los retardos y la "
        "jornada promedio.",
        "La tabla **Día por día** da los mismos datos por fecha; **Más retardos** lista a quienes más llegaron tarde.",
    ])
    m.seccion("Nómina por departamento")
    m.figura("11_reporte_nomina.jpg", "Nómina mensual, quincena y salario promedio de cada área.")
    m.p("Muestra lo que cuesta la plantilla activa al mes y por quincena, el salario promedio y el rango de "
        "salarios. La tabla compara las áreas con una barra. No incluye impuestos ni cuotas del IMSS: es la suma "
        "de los salarios brutos.")
    m.seccion("Base de datos en Atlas")
    m.figura("12_reporte_atlas.jpg", "Estado de la base: conteos, espacio usado e índices.")
    m.p("Esta pestaña es más técnica: cuántos documentos hay en cada colección, cuántos vienen de la carga masiva "
        "de 100,000 empleados, el espacio usado del plan gratuito (512 MB) y si los índices están creados. Si "
        "algún índice aparece como faltante, avisa a quien administra el sistema.")
    m.seccion("Descargar en CSV y abrir en Excel")
    m.p("**Descargar CSV** (asistencia) y **CSV de la quincena** (nómina, de todos o de un área con el ícono de "
        "descarga de cada fila) generan archivos que Excel abre con acentos y ñ correctos.")
    m.pasos([
        "Pulsa el botón de descarga; el navegador guarda el archivo (por ejemplo `asistencia_2026-11-20_2026-12-03.csv`).",
        "Ábrelo con doble clic o desde Excel con **Archivo → Abrir**.",
        "Si las columnas salen juntas, usa **Datos → Texto en columnas** con la coma como separador.",
    ])

    # ------------------------------------------------------------------ 7
    m.capitulo("Desde el celular",
               "La aplicación se adapta a pantallas pequeñas: puedes tomar la asistencia en la puerta del negocio.")
    m.figura_al_lado("13_movil.jpg", "Asistencia en un celular.", [
        "En el celular la barra muestra las secciones en una fila que se desliza de lado; la sección activa sigue "
        "en terracota.",
        "Las tarjetas y gráficas se acomodan una debajo de otra y las cifras del día quedan en dos columnas.",
        "Las tablas anchas se desplazan dentro de su tarjeta: desliza a la izquierda para ver los botones "
        "**Entrada** y **Salida**.",
        "Consejos para tomar la asistencia en la entrada:",
        ["filtra por departamento para tener menos filas;",
         "busca por nombre en lugar de bajar la lista;",
         "agrega la página a la pantalla de inicio desde el menú del navegador."],
    ], ancho_imagen=176, max_alto=372)

    # ------------------------------------------------------------------ 8
    m.capitulo("Mensajes y preguntas frecuentes",
               "Qué significa cada aviso de la aplicación y cómo resolver las dudas más comunes.")
    m.seccion("Mensajes de la aplicación")
    m.tabla(["Mensaje", "Qué significa", "Qué hacer"], [
        ["Revisa N campos marcados en rojo", "Hay datos que no cumplen las reglas.", "Corrige cada campo según su "
                                                                                     "explicación."],
        ["Ya hay un empleado registrado con ese correo", "El correo pertenece a otra persona.",
         "Verifica que no esté dada de alta o usa otro correo."],
        ["… ya registró su entrada hoy", "Solo se permite una entrada por día.", "Nada; la primera hora se conserva."],
        ["… no tiene entrada registrada hoy", "Se pulsó Salida sin una entrada previa.", "Registra primero la entrada."],
        ["Se cruza con vacaciones del … al …", "La persona ya tiene una ausencia en esas fechas.",
         "Cambia las fechas o revisa la solicitud anterior."],
        ["Pide N días hábiles y solo tiene M disponibles", "No le alcanza el saldo de vacaciones.",
         "Reduce los días o espera a su siguiente aniversario."],
        ["Tendrá derecho a vacaciones al cumplir un año", "Aún no cumple su primer año.",
         "Registra un permiso en lugar de vacaciones."],
        ["Esa solicitud ya había sido resuelta", "Alguien la aprobó o rechazó antes.", "Recarga la lista."],
        ["La página caducó o el formulario no es válido", "El formulario es viejo o el servidor se reinició.",
         "Recarga la página e inténtalo de nuevo."],
        ["No se pudo consultar MongoDB Atlas", "No hay internet o la base no permite la conexión.",
         "Revisa tu internet y avisa a quien instaló el sistema."],
    ], [0.36, 0.32, 0.32])
    m.seccion("Preguntas frecuentes")
    m.definiciones([
        ("¿Puedo cambiar la hora de una entrada?", "No desde la pantalla: la hora se toma del reloj al pulsar el "
                                                    "botón para que el registro sea confiable."),
        ("¿Por qué alguien no aparece en Asistencia?", "Porque está dado de baja o porque el filtro de "
                                                        "departamento o la búsqueda lo ocultan."),
        ("¿Se pueden pedir vacaciones de medio día?", "No; la unidad es el día hábil. Para unas horas usa un "
                                                       "permiso de un día con el motivo."),
        ("¿Qué pasa con los fines de semana?", "No cuentan como días de permiso ni de vacaciones y la asistencia "
                                                "es opcional."),
        ("¿La nómina incluye impuestos?", "No. Es la suma de los salarios brutos mensuales; la quincena es la mitad."),
        ("¿Puedo usarlo en dos computadoras?", "Sí: los datos están en MongoDB Atlas y se ven igual desde "
                                                "cualquier navegador que abra la dirección del servidor."),
    ], 0.36)

    # ------------------------------------------------------------------ 9
    m.capitulo("Glosario", "Palabras que aparecen en la aplicación y en este manual.")
    m.definiciones([
        ("Activo / Baja", "Estado de un empleado. Una baja conserva su historial y se puede reactivar."),
        ("Antigüedad", "Tiempo desde la fecha de ingreso; define los días de vacaciones."),
        ("CSV", "Archivo de texto con columnas separadas por comas que abre Excel."),
        ("Día hábil", "Día de lunes a viernes; es la unidad de los permisos y las vacaciones."),
        ("Incapacidad", "Ausencia por enfermedad, normalmente con constancia del IMSS."),
        ("Jornada completa", "Día con entrada y salida registradas."),
        ("LFT", "Ley Federal del Trabajo; sus artículos 76 y 80 fijan los días de vacaciones y la prima."),
        ("NSS", "Número de Seguridad Social del IMSS (11 dígitos)."),
        ("Periodo vacacional", "Año que va de un aniversario de ingreso al siguiente."),
        ("Prima vacacional", "Pago adicional de al menos el 25 % del salario de los días de vacaciones."),
        ("Quincena", "Mitad del salario mensual."),
        ("Retardo", f"Entrada más de {cfg.TOLERANCIA_MIN} minutos después del inicio del turno."),
        ("RFC", "Registro Federal de Contribuyentes; el de persona física tiene 13 caracteres."),
        ("Tolerancia", f"Los {cfg.TOLERANCIA_MIN} minutos de gracia antes de contar retardo."),
        ("Turno", "Horario de trabajo: " + ", ".join(f"{n.lower()} ({a:%H:%M} a {b:%H:%M})" for n, (a, b) in turnos)
         + "."),
    ], 0.27)
