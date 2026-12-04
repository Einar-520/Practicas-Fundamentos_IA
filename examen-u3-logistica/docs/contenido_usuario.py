"""Contenido del manual de usuario."""
from __future__ import annotations

from plantilla_pdf import (C, P, Spacer, capitulo, figura, nota, num, pct, seccion, subseccion, tabla, tarjetas,
                           vinetas)


def contenido(m: dict, cfg, capturas, resultados) -> list:
    d, rf, km, red, ver = m["datos"], m["random_forest"], m["kmeans"], m.get("cnn", {}), m["verificacion"]
    us = m.get("usuarios")
    cap = lambda nombre: capturas / f"{nombre}.jpg"  # noqa: E731
    url = f"http://127.0.0.1:{cfg.PUERTO}"
    h = []

    # ------------------------------------------------------------------ 1
    h += capitulo(1, "Introducción", "Este manual explica, paso a paso, cómo usar el Sistema Inteligente de "
                  "Distribución de Logística Mexicana S.A. de C.V. desde el navegador, sin necesidad de programar.")
    h += seccion("1.1 ¿Para qué sirve el sistema?")
    h.append(P("La empresa entrega miles de paquetes al día y necesita anticipar cuáles llegarán tarde, conocer los "
               "tipos de envío que maneja y leer de forma automática los códigos postales escritos a mano en las "
               "guías. El sistema resuelve esas tres necesidades con inteligencia artificial:"))
    h += tabla(["Necesidad", "Técnica", "Qué obtienes en pantalla"], [
        ["¿Este envío llegará con retraso?", "<b>Random Forest</b> (aprendizaje supervisado)",
         "La probabilidad de retraso, el veredicto y las acciones sugeridas para un envío que tú capturas."],
        ["¿Qué tipos de envío tenemos?", "<b>K-Means</b> (aprendizaje no supervisado)",
         "Tres segmentos de envíos con su tamaño, su porcentaje de retrasos y sus rasgos."],
        ["¿Qué código postal está escrito?", "<b>Red neuronal convolucional</b> (aprendizaje profundo)",
         "Los cinco dígitos que dibujas, reconocidos por la red, con su nivel de confianza."],
    ], [0.27, 0.27, 0.46], titulo="Las tres preguntas que responde el sistema")
    h.append(P(f"Los modelos se entrenan con <b>{num(d['total'])} envíos</b> simulados con la misma regla del "
               "programa del examen y con las 70,000 imágenes de dígitos de MNIST. Una quinta actividad revisa que "
               f"todo esté correcto. Además, el sistema guarda <b>{num(cfg.TOTAL_USUARIOS)} usuarios</b> (los clientes "
               "de la plataforma) en la base de datos en la nube MongoDB Atlas, donde puedes buscarlos y consultarlos."))
    h += seccion("1.2 ¿A quién va dirigido?")
    h.append(P("A coordinadores de logística, supervisores de almacén y a cualquier persona que quiera consultar "
               "el riesgo de un envío o revisar los resultados de los modelos. Solo se necesita saber usar un "
               "navegador web. La instalación inicial la hace normalmente el área de sistemas (ver capítulo 2)."))
    h += seccion("1.3 Requisitos")
    h += tabla(["Elemento", "Requisito"], [
        ["Navegador", "Chrome, Edge o Firefox actualizados (en computadora, tableta o celular)."],
        ["Servidor", "Windows con WSL (Ubuntu) o Linux, con Python 3.10 o superior."],
        ["Memoria", "8 GB de RAM recomendados para entrenar con 1,000,000 de envíos (el proceso usa unos 2.6 GB)."],
        ["Espacio en disco", "Unos 300 MB para datos, modelos y resultados (sin contar las bibliotecas)."],
        ["Internet", "Para instalar las bibliotecas, descargar MNIST la primera vez (unos 60 MB) y usar la "
                     "sección Usuarios, que consulta MongoDB Atlas."],
    ], [0.22, 0.78])
    h += seccion("1.4 Convenciones de este manual")
    h.append(vinetas([
        "Los <b>botones</b> y opciones de la pantalla aparecen en negritas: <b>Ejecutar todo</b>.",
        f"Los comandos, archivos y direcciones aparecen en letra de máquina: {C('python app.py')}.",
        "Los recuadros de color destacan información: azul para notas, verde para consejos y ámbar para "
        "avisos importantes.",
        "Las cifras de ejemplo son las obtenidas con 1,000,000 de envíos y la semilla 42; si cambias el número de "
        "envíos verás valores ligeramente distintos.",
    ]))

    # ------------------------------------------------------------------ 2
    h += capitulo(2, "Primeros pasos", "Cómo iniciar el sistema, abrirlo en el navegador y entrenar los modelos "
                  "por primera vez.")
    h += seccion("2.1 Iniciar el servidor")
    h.append(P("Abre una terminal de Ubuntu (WSL), entra a la carpeta del repositorio y ejecuta:"))
    h.append(P(C("bash examen-u3-logistica/ejecutar.sh web")))
    h.append(P(f"Cuando aparezca el mensaje <i>Abre {url} en el navegador</i>, el sistema está listo. Deja la "
               "terminal abierta mientras lo usas; para detenerlo presiona <b>Ctrl + C</b>."))
    h.append(nota("Si el sistema aún no está instalado, sigue la sección «Instalación» del manual técnico o del "
                  f"archivo {C('README.md')}. Solo se hace una vez.", "info"))
    h += seccion("2.2 Abrir la aplicación")
    h.append(P(f"Escribe {C(url)} en la barra de direcciones del navegador de Windows. Verás el "
               "<b>Panel general</b> (figura 1). Si es la primera vez, las tarjetas indicarán «Pendiente» y los "
               "indicadores mostrarán un guion porque todavía no hay resultados."))
    h.append(figura(cap("01_panel"), "Panel general: presentación del sistema, formulario para ejecutar las cinco "
                    "actividades e indicadores principales."))
    h += seccion("2.3 Entrenar los modelos por primera vez")
    h.append(vinetas([
        "En el recuadro <b>Ejecutar las cinco actividades</b> del panel, revisa los valores: "
        f"<b>Envíos a generar</b> ({num(cfg.TOTAL_ENVIOS)} por omisión) y <b>Épocas de la CNN</b> ({cfg.EPOCAS_CNN}).",
        "Pulsa <b>Ejecutar todo</b>. Abajo a la derecha aparece la <b>bitácora</b> con el avance de cada actividad.",
        "Espera a que la bitácora diga <b>Completada</b>. Con 1,000,000 de envíos tarda unos 8 minutos en una "
        "computadora con 8 núcleos; la red convolucional ocupa la mayor parte del tiempo.",
        "La página se actualiza sola y los indicadores muestran los resultados.",
    ], numeradas=True))
    h.append(nota("Puedes seguir navegando mientras se entrena: la bitácora te acompaña en todas las páginas. Para "
                  "una prueba rápida usa 50,000 envíos y 1 época (menos de 2 minutos).", "consejo"))
    h.append(nota("Solo se ejecuta una tarea a la vez. Si pulsas otro botón mientras una tarea está en curso, el "
                  "sistema te avisará que esperes a que termine.", "aviso"))
    h += seccion("2.4 Alternativa: ejecutar desde la terminal")
    h.append(P("Las mismas cinco actividades se pueden ejecutar sin navegador, tal como el programa original:"))
    h += tabla(["Comando", "Qué hace"], [
        [C("bash examen-u3-logistica/ejecutar.sh consola"), "Las cinco actividades con 1,000,000 de envíos."],
        [C("... consola --envios 50000 --epocas 1"), "Prueba rápida con menos datos y una época."],
        [C("... consola --sin-cnn"), "Omite la red convolucional (actividades 1, 2, 3 y 5)."],
        [C("... consola --solo kmeans"), f"Una sola actividad: {C('datos')}, {C('random_forest')}, {C('kmeans')}, "
                                          f"{C('cnn')} o {C('verificacion')}."],
    ], [0.45, 0.55])

    # ------------------------------------------------------------------ 3
    h += capitulo(3, "Conocer la interfaz", "Todas las pantallas comparten la misma estructura; aprenderla una vez "
                  "basta para moverte por el sistema.")
    h += seccion("3.1 Partes de la pantalla")
    h += tabla(["Zona", "Ubicación", "Para qué sirve"], [
        ["Menú lateral", "Izquierda (arriba en celulares)", "Cambiar de sección. El número indica la actividad y el "
         "punto verde, que ya tiene resultados."],
        ["Encabezado", "Arriba", "Nombre de la sección, fecha de la última actualización y el botón para volver a "
         "ejecutar la actividad."],
        ["Contenido", "Centro", "Indicadores, formularios, gráficas y tablas de la sección."],
        ["Bitácora", "Abajo a la derecha", "Aparece mientras una tarea se ejecuta. Se puede ocultar con la ×."],
    ], [0.18, 0.25, 0.57], titulo="Zonas de la interfaz")
    h += seccion("3.2 Indicadores del panel general")
    h.append(P("La fila de indicadores resume el estado de los modelos. Cada tarjeta tiene una franja de color "
               "y una nota que explica la cifra:"))
    h += tabla(["Indicador", "Valor actual", "Cómo interpretarlo"], [
        ["Envíos analizados", num(d["total"]), "Tamaño del conjunto de datos generado en la Actividad 1."],
        ["Envíos con retraso", f"{d['porcentaje_retrasos']:.1f} %", "Proporción de envíos que llegaron tarde en los datos."],
        ["AUC Random Forest", f"{rf['auc']:.3f}", "Capacidad del modelo para distinguir envíos a tiempo y retrasados "
         "(0.5 es azar, 1 es perfecto)."],
        ["Silueta K-Means", f"{km['silueta']:.3f}", "Qué tan separados están los segmentos (de −1 a 1)."],
        ["Exactitud CNN", pct(red.get("exactitud", 0)), "Porcentaje de dígitos de prueba que la red reconoce bien."],
        ["Validaciones", f"{ver['correctas']} / {ver['total']}", "Comprobaciones correctas de la Actividad 5."],
    ], [0.24, 0.16, 0.60], numericas=(1,))
    h.append(figura(cap("02_panel_flujo"), "Indicadores y flujo del sistema: cada tarjeta muestra el estado de una "
                    "actividad, su resumen y los botones Detalle y Ejecutar."))
    h += seccion("3.3 Estados de una actividad")
    h += tabla(["Estado", "Significado", "Qué hacer"], [
        ["<font color='#1f7a5f'><b>Completa</b></font>", "La actividad ya se ejecutó y sus archivos existen.", "Nada; consulta sus resultados."],
        ["<font color='#5f6f6a'><b>Pendiente</b></font>", "Todavía no se ejecuta o faltan sus archivos.", "Pulsa <b>Ejecutar</b>."],
        ["<font color='#b8741a'><b>Desactualizada</b></font>", "Los datos se generaron después de entrenar este modelo.",
         "Vuelve a ejecutar la actividad para que use los datos nuevos."],
    ], [0.2, 0.45, 0.35])
    h += seccion("3.4 La bitácora de tareas")
    h.append(P("Al ejecutar cualquier actividad aparece un panel oscuro con el nombre de la tarea, su estado "
               "(<b>En curso</b>, <b>Completada</b> o <b>Error</b>), el tiempo transcurrido y los mensajes del "
               "proceso, como en la consola del programa original. Al terminar, la página se actualiza sola; también "
               "puedes pulsar <b>Ver resultados</b>."))
    h.append(figura(cap("14_bitacora"), "Bitácora al terminar la verificación: cada línea indica la hora y el "
                    "resultado de un paso."))

    # ------------------------------------------------------------------ 4
    h += capitulo(4, "Generación de datos", "Actividad 1: simula los envíos con los que se entrenan el Random "
                  "Forest y el K-Means.")
    h += seccion("4.1 Qué muestra la pantalla")
    h.append(P("La sección <b>Generación de datos</b> explica la regla con que se simula cada envío, muestra cuántos "
               "envíos se retrasaron y presenta estadísticas, gráficas y los primeros 10 registros."))
    h.append(figura(cap("03_datos"), "Generación de datos: regla del programa original y formulario para regenerar."))
    h += seccion("4.2 Las variables de un envío")
    filas = []
    for variable in cfg.VARIABLES:
        nombre, unidad, descripcion = cfg.DESCRIPCION_VARIABLES[variable]
        minimo, maximo, entero = cfg.RANGOS[variable]
        rango = f"{minimo:g} a {maximo:g} {unidad}" if unidad != "nivel 1–10" else "1 a 10"
        filas.append([f"<b>{nombre}</b>", descripcion, rango, "Entero" if entero else "Decimal"])
    filas.append(["<b>Retraso</b>", "Resultado: 1 si el envío llegó tarde, 0 si llegó a tiempo.", "0 o 1", "Entero"])
    h += tabla(["Variable", "Descripción", "Rango", "Tipo"], filas, [0.16, 0.5, 0.2, 0.14],
               titulo="Columnas del conjunto de datos")
    h.append(P("Cada variable suma riesgo: más distancia, más tráfico, más horas de preparación, más peso o más "
               "paquetes aumentan la probabilidad de retraso. La regla convierte esa suma en probabilidad con la "
               "función sigmoide y después «lanza una moneda cargada» para decidir si el envío se retrasó."))
    h += seccion("4.3 Generar o regenerar los datos")
    h.append(vinetas([
        f"Escribe el número de envíos en el campo <b>Envíos</b> (de {num(cfg.MINIMO_ENVIOS)} a {num(cfg.MAXIMO_ENVIOS)}).",
        "Pulsa <b>Regenerar datos</b> y espera a que la bitácora diga <b>Completada</b>.",
        "Vuelve a ejecutar el Random Forest, el K-Means y la verificación para que usen los datos nuevos "
        "(aparecerán como <b>Desactualizada</b>).",
    ], numeradas=True))
    h.append(figura(cap("04_datos_estadisticas"), "Resumen de los datos generados y explicación de la alta proporción "
                    "de retrasos."))
    h.append(nota(f"El {d['porcentaje_retrasos']:.0f} % de los envíos se retrasa porque la distancia (de 1 a 1,500 km) pesa "
                  "mucho en la regla: un envío promedio de 750 km ya tiene una probabilidad muy alta. Por eso, además "
                  "de la exactitud, se revisan el AUC, la precisión y el recall.", "info"))

    # ------------------------------------------------------------------ 5
    h += capitulo(5, "Predicción de retrasos", "Actividad 2: consulta el riesgo de que un envío llegue tarde con "
                  "el Random Forest.")
    h += seccion("5.1 Calcular el riesgo de un envío")
    h.append(vinetas([
        "Abre <b>Random Forest</b> en el menú lateral.",
        "En <b>Predecir el retraso de un envío</b>, ajusta las cinco variables con la barra deslizante o "
        "escribiendo el valor en la casilla. También puedes pulsar un ejemplo: <b>Entrega local</b>, "
        "<b>Ruta regional</b> o <b>Foráneo saturado</b>.",
        "Pulsa <b>Calcular riesgo de retraso</b>. A partir de ese momento el resultado se recalcula solo cada vez "
        "que cambias un valor.",
    ], numeradas=True))
    h.append(figura(cap("05_prediccion_retraso"), "Predicción de un envío foráneo saturado: el modelo anticipa un "
                    "retraso y sugiere dos acciones.", ancho=0.84))
    h += seccion("5.2 Interpretar el resultado")
    h += tabla(["Dato", "Significado"], [
        ["<b>Veredicto</b>", "«Llegará con retraso» (rojo) o «Llegará a tiempo» (verde), según el Random Forest."],
        ["<b>Probabilidad de retraso</b>", "Promedio de la probabilidad que calcula cada uno de los 100 árboles. La "
         "barra de colores la ubica entre 0 % y 100 %; la marca central es el umbral de 50 %."],
        ["<b>Árboles que votan «retraso»</b>", "De los 100 árboles, cuántos predicen retraso."],
        ["<b>Ajustada a la proporción real</b>", "El modelo se entrenó como si hubiera tantos envíos a tiempo como "
         f"retrasados; este valor corrige su probabilidad con la proporción real ({d['porcentaje_retrasos']:.0f} %)."],
        ["<b>Probabilidad según la regla original</b>", "La probabilidad exacta con que se generaron los datos. Sirve "
         "para comparar al modelo contra la «verdad»."],
        ["<b>Segmento K-Means</b>", "Grupo de envíos al que pertenece y su porcentaje histórico de retrasos."],
        ["<b>Qué empuja el riesgo</b>", "Aporte de cada variable a la puntuación: las barras rojas suben el riesgo y "
         "las verdes lo bajan."],
        ["<b>Acciones sugeridas</b>", "Si se espera retraso, recomendaciones para las dos variables que más pesan."],
    ], [0.3, 0.7], titulo="Elementos del resultado de una predicción")
    h.append(figura(cap("06_prediccion_a_tiempo"), "Resultado de una entrega local: el riesgo es mínimo y no se "
                    "sugieren acciones.", ancho=0.62))
    h.append(nota("Que la probabilidad del modelo sea más baja que la ajustada es normal: es efecto del parámetro "
                  + C('class_weight="balanced"') + " del programa original, que hace al modelo más atento a los "
                  "envíos que sí llegan a tiempo, que son pocos.", "info"))
    h += seccion("5.3 Las métricas del modelo")
    h.append(P(f"En la parte superior de la página se muestra qué tan bien funciona el modelo con "
               f"{num(rf['prueba'])} envíos que no vio durante el entrenamiento:"))
    h.append(tarjetas([("Exactitud", pct(rf["accuracy"]), "aciertos totales"),
                       ("Precisión", pct(rf["precision"]), "de los marcados como retraso"),
                       ("Recall", pct(rf["recall"]), "retrasos detectados"),
                       ("F1", f"{rf['f1']:.4f}", "equilibrio precisión-recall"),
                       ("AUC", f"{rf['auc']:.4f}", "capacidad de distinguir")]))
    h += tabla(["Métrica", "Pregunta que responde"], [
        ["Exactitud", "De todos los envíos, ¿cuántos clasificó bien?"],
        ["Precisión", "Cuando el modelo dice «retraso», ¿qué tan seguido acierta?"],
        ["Recall (sensibilidad)", "De los envíos que de verdad se retrasaron, ¿cuántos detectó?"],
        ["F1", "Un solo número que equilibra precisión y recall."],
        ["AUC ROC", "Si tomo un envío retrasado y uno a tiempo al azar, ¿con qué probabilidad el modelo da más "
                    "riesgo al retrasado?"],
        ["Línea base", f"Exactitud de un modelo que siempre dijera «retraso» ({pct(rf['linea_base'])}). Por eso el "
                       "AUC es la métrica más informativa aquí."],
    ], [0.24, 0.76])
    h.append(figura(cap("07_rf_metricas"), "Métricas, matriz de confusión, curva ROC e importancia de las variables "
                    "del Random Forest."))

    # ------------------------------------------------------------------ 6
    h += capitulo(6, "Segmentación de envíos", "Actividad 3: conoce los tres tipos de envío que encontró K-Means.")
    h += seccion("6.1 Qué es un segmento")
    h.append(P("K-Means agrupa envíos parecidos <b>sin mirar si se retrasaron</b>. Cada grupo (cluster) tiene un "
               "envío «típico» llamado centroide. El sistema le pone nombre a cada grupo según las variables en que "
               "su centroide más se aleja del promedio, por ejemplo «Tráfico alto · Pocos paquetes»."))
    h.append(figura(cap("08_kmeans"), "Indicadores de K-Means y tarjetas de los tres segmentos encontrados."))
    h += seccion("6.2 Leer las tarjetas de los segmentos")
    h.append(vinetas([
        "La franja de color identifica al cluster en todas las gráficas.",
        "Debajo del nombre aparecen el número de envíos del grupo, su porcentaje del total y el porcentaje de "
        "envíos del grupo que se retrasaron.",
        "Cada variable muestra su valor promedio en el grupo y, a la derecha, cuántas desviaciones estándar (σ) "
        "se aleja del promedio general. En verde, el grupo tiene <b>más</b> de esa variable; en ámbar, <b>menos</b>.",
    ]))
    filas = []
    for p in km["perfil"]:
        filas.append([f"<b>{int(p['cluster'])}</b>", p["nombre"], num(p["envios"]), f"{p['porcentaje_retrasos']:.1f} %",
                      f"{p['trafico']:.1f}", f"{p['paquetes']:.1f}"])
    h += tabla(["Cluster", "Nombre", "Envíos", "Retrasos", "Tráfico medio", "Paquetes medios"], filas,
               [0.1, 0.34, 0.14, 0.13, 0.14, 0.15], numericas=(2, 3, 4, 5), titulo="Segmentos con 1,000,000 de envíos")
    h.append(P("Uso práctico: el segmento con más paquetes concentra la mayor proporción de retrasos, por lo que "
               "conviene reforzar su consolidación y carga; el de tráfico bajo es el más puntual y puede servir de "
               "referencia para programar salidas."))
    h += seccion("6.3 Gráficas de la sección")
    h += tabla(["Gráfica", "Qué observar"], [
        ["Tráfico contra paquetes", "Las dos variables que más separan a los grupos: se ven tres regiones de color."],
        ["Distancia contra peso", "La gráfica del original. Estas variables casi no separan los grupos, por eso los "
                                  "colores se mezclan."],
        ["Proyección PCA", "Las cinco variables resumidas en dos ejes para ver todo a la vez."],
        ["Método del codo", "Cómo baja la inercia al aumentar el número de clusters; ayuda a justificar k = 3."],
    ], [0.3, 0.7])
    h.append(figura(resultados / "segmentacion_separacion.png", "Segmentación por tráfico y paquetes "
                    "(muestra de 15,000 envíos).", ancho=0.78))

    # ------------------------------------------------------------------ 7
    h += capitulo(7, "Lector de códigos postales", "Actividad 4: dibuja un código postal y deja que la red "
                  "convolucional lo lea.")
    h += seccion("7.1 Leer un código dibujado")
    h.append(vinetas([
        "Abre <b>Red convolucional</b> en el menú lateral.",
        "Dibuja <b>un dígito por casilla</b> con el ratón, el dedo o un lápiz digital. El borde de la casilla se "
        "vuelve verde cuando tiene trazo.",
        "Pulsa <b>Leer código</b>. Debajo de cada casilla aparece el dígito reconocido, la imagen de 28 × 28 "
        "píxeles que analizó la red y su confianza.",
        "El recuadro oscuro muestra el <b>código reconocido</b> completo. Las casillas vacías aparecen como «·».",
        "Pulsa <b>Limpiar</b> para empezar de nuevo.",
    ], numeradas=True))
    h.append(figura(cap("09_cnn_lector"), "El código 44100 dibujado a mano y reconocido por la red con confianza "
                    "cercana a 100 %."))
    h += seccion("7.2 Consejos para dibujar")
    h.append(vinetas([
        "Usa casi toda la casilla: el sistema recorta y centra el trazo, pero los trazos muy pequeños pierden detalle.",
        "Dibuja con trazos continuos, como escribirías en una guía.",
        "Escribe el 1 como una línea vertical y el 7 sin raya en medio, como en las imágenes de MNIST.",
        "Si un dígito sale con confianza baja, límpialo y vuelve a dibujarlo.",
    ]))
    h += seccion("7.3 Probar con imágenes reales de MNIST")
    h.append(P("El botón <b>Probar con 5 imágenes de MNIST</b> toma cinco dígitos al azar del conjunto de prueba "
               "(escritos por personas reales), los coloca en las casillas y muestra el dígito real junto al "
               "reconocido."))
    h.append(figura(cap("10_cnn_mnist"), "Cinco imágenes de prueba de MNIST: el valor real aparece junto al "
                    "reconocido."))
    if red:
        h.append(P(f"La red reconoce correctamente el <b>{pct(red['exactitud'])}</b> de las {num(red['prueba'])} imágenes "
                   f"de prueba ({num(red['errores'])} errores). En la misma página se muestran la curva de "
                   "entrenamiento, la matriz de confusión y la exactitud por dígito."))

    # ------------------------------------------------------------------ 8
    h += capitulo(8, "Verificación del sistema", "Actividad 5: confirma que los datos y los modelos están completos "
                  "y funcionan.")
    h.append(P(f"La sección <b>Verificación</b> ejecuta {ver['total']} comprobaciones. Las cuatro marcadas como "
               "<b>Original del examen</b> son las del programa del profesor; las demás se agregaron para revisar "
               "rangos, reproducibilidad, modelos guardados y métricas mínimas. Un círculo indica el porcentaje de "
               "comprobaciones correctas."))
    h.append(figura(cap("12_verificacion"), "Verificación general con todas las comprobaciones correctas.", ancho=0.86))
    h += seccion("8.1 Cuándo verificar")
    h.append(vinetas([
        "Después de <b>Ejecutar todo</b> (se verifica automáticamente al final).",
        "Después de volver a ejecutar una actividad por separado: la verificación aparecerá como "
        "<b>Desactualizada</b>; pulsa <b>Verificar de nuevo</b>.",
        "Antes de presentar resultados, para asegurar que todo coincide.",
    ]))
    h.append(nota("Si una comprobación falla, aparece con una ✕ roja y su detalle explica la causa. Las demás se "
                  "siguen revisando, así puedes ver todos los problemas de una vez.", "aviso"))

    # ------------------------------------------------------------------ 9
    h += capitulo(9, "Usuarios en MongoDB Atlas", f"Inserta los {num(cfg.TOTAL_USUARIOS)} usuarios de la plataforma "
                  "en la nube y búscalos por nombre, ciudad, tipo o folio.")
    h.append(P("Los <b>usuarios</b> son los clientes que mandan paquetes con la empresa: personas (Particular), "
               "pequeñas y medianas empresas (PyME) y empresas grandes (Corporativo) de 20 ciudades del país. Se "
               "guardan en <b>MongoDB Atlas</b>, una base de datos en la nube, así que esta sección necesita internet."))
    h.append(figura(cap("16_usuarios"), "Sección Usuarios: cómo se hace la carga, indicadores y resumen por tipo y "
                    "por estado."))
    h += seccion("9.1 Insertar los usuarios")
    h.append(vinetas([
        f"Abre <b>Usuarios · Atlas</b> en el menú lateral (número 06).",
        f"Pulsa <b>Insertar {num(cfg.TOTAL_USUARIOS)} usuarios</b>. La bitácora muestra el avance de cada uno de los "
        f"{cfg.TOTAL_USUARIOS // cfg.BLOQUE_USUARIOS} bloques de {num(cfg.BLOQUE_USUARIOS)} usuarios.",
        "Espera a que diga <b>Completada</b>"
        + (f": la carga tardó {us['segundos'] / 60:.0f} minutos ({num(us['docs_por_segundo'])} usuarios por segundo)."
           if us else ": tarda unos dos minutos.")
        + " La página se actualiza sola.",
    ], numeradas=True))
    h.append(nota("No hay riesgo de duplicar usuarios: si la carga ya está completa, el botón cambia a <b>Verificar "
                  "la carga</b> y solo cuenta los usuarios. Si una carga se interrumpe (por ejemplo, se cae el "
                  "internet), vuelve a pulsar el botón: continúa donde se quedó.", "consejo"))
    h += seccion("9.2 Leer los indicadores")
    h += tabla(["Indicador", "Valor actual", "Qué significa"], [
        ["Usuarios en Atlas", num(us["lote_total"]) if us else "—", "Usuarios guardados en la colección."],
        ["Tiempo de inserción", f"{us['segundos']:.1f} s" if us else "—", "Lo que tardó la carga y en cuántos bloques."],
        ["Velocidad", f"{num(us['docs_por_segundo'])} docs/s" if us else "—", "Usuarios guardados por segundo."],
        ["Usuarios activos", num(us["activos"]) if us else "—", "Clientes que siguen usando la plataforma."],
        ["Espacio del clúster", f"{us['uso_mb_despues']:.1f} MB" if us else "—", "Lo que ocupa toda la base de datos; "
                                                                                 "el plan gratuito admite 512 MB."],
    ], [0.24, 0.18, 0.58], numericas=(1,))
    h.append(P("Debajo, <b>Usuarios por tipo</b> muestra cuántos clientes hay de cada tipo y cuántos envíos hacen "
               "al mes en promedio, y <b>Estados con más usuarios</b> muestra los ocho estados con más clientes. "
               "Los tres tipos de usuario son:"))
    h += tabla(["Tipo", "Quién es", "Envíos al mes"], [
        ["Particular", "Una persona que manda paquetes de vez en cuando.", "0 a 6"],
        ["PyME", "Un negocio pequeño o mediano: papelería, farmacia, ferretería, abarrotes…", "5 a 60"],
        ["Corporativo", "Una empresa grande (razón social S.A. de C.V.) con envíos frecuentes.", "50 a 400"],
    ], [0.18, 0.62, 0.2])
    h += seccion("9.3 Buscar usuarios")
    h.append(P("En <b>Consulta en Atlas</b> escribe en <b>Buscar</b> parte de un nombre, correo, ciudad, estado o "
               "empresa, elige un <b>Tipo</b> si quieres y pulsa <b>Buscar</b>. No importa si usas mayúsculas. "
               "Para ver a un usuario en particular escribe su folio, por ejemplo <b>USR-000123</b>. "
               "<b>Limpiar</b> quita los filtros."))
    h.append(figura(cap("17_usuarios_consulta"), "Búsqueda de PyMEs de Mérida: cada fila muestra el folio, el nombre "
                    "y la empresa, el contacto, la ciudad, el tipo, los envíos al mes, la fecha de registro y si el "
                    "usuario está activo."))
    h += seccion("9.4 Cambiar de página")
    h.append(P(f"Los resultados se muestran de {cfg.USUARIOS_POR_PAGINA} en {cfg.USUARIOS_POR_PAGINA}, ordenados por "
               "folio. Debajo de la tabla verás qué usuarios estás viendo y los botones de página: la primera, la "
               "última y las cercanas a la actual; ‹ y › avanzan o regresan una página. La búsqueda se conserva al "
               "cambiar de página."))
    h.append(figura(cap("18_usuarios_paginacion"), "Final de la tabla con el rango de usuarios mostrado y los "
                    "botones de página.", ancho=0.86))

    # ------------------------------------------------------------------ 10
    h += capitulo(10, "Documentación, descargas y celular", "Otros recursos disponibles desde la interfaz.")
    h += seccion("10.1 Sección Documentación")
    h.append(P("Desde <b>Documentación</b> se abren este manual y el manual técnico en PDF, y se consulta la "
               "arquitectura del sistema, los módulos y los comandos principales."))
    h.append(figura(cap("13_documentacion"), "Sección Documentación con los manuales y la arquitectura en capas."))
    h += seccion("10.2 Archivos que puedes descargar")
    h += tabla(["Archivo", "Dónde", "Contenido"], [
        [C("importancia_variables.csv"), "Random Forest", "Importancia de cada variable en el modelo."],
        [C("perfil_clusters.csv"), "K-Means", "Promedio de cada variable por cluster."],
        ["Gráficas PNG", "Todas las secciones", "Haz clic en una gráfica para abrirla en tamaño completo."],
        ["Manuales PDF", "Documentación", "Manual de usuario y manual técnico."],
    ], [0.3, 0.22, 0.48])
    h += seccion("10.3 Uso en celular o tableta")
    h.append(P(f"La interfaz se adapta a pantallas pequeñas: el menú pasa a la parte superior y se desliza de lado, "
               "y las tarjetas se acomodan en una columna. Para usarla desde otro equipo de la red, quien administra "
               f"el sistema debe iniciarlo con {C('LOGISTICA_HOST=0.0.0.0')}."))
    h.append(figura(cap("15_movil"), "Panel general en un celular: el menú pasa arriba y las tarjetas se apilan.", ancho=0.34))

    # ------------------------------------------------------------------ 11
    h += capitulo(11, "Solución de problemas", "Mensajes que puedes encontrar y cómo resolverlos.")
    h += tabla(["Problema o mensaje", "Causa probable", "Solución"], [
        ["El navegador no abre la página.", "El servidor no está iniciado o el puerto está ocupado.",
         f"Inicia con {C('ejecutar.sh web')}. Para otro puerto: {C('LOGISTICA_PUERTO=8080')}."],
        ["«Sin resultados todavía».", "La actividad no se ha ejecutado.", "Pulsa <b>Ejecutar ahora</b>."],
        ["«Primero ejecuta la Actividad 1…».", "No existen los datos de envíos.", "Ejecuta <b>Generación de datos</b> o <b>Ejecutar todo</b>."],
        ["«La sesión expiró. Recarga la página».", "El servidor se reinició y la página es de la sesión anterior.",
         "Recarga la página (F5)."],
        ["«Ya se está ejecutando…».", "Solo se permite una tarea a la vez.", "Espera a que la bitácora diga Completada."],
        ["«PyTorch no está instalado».", "Falta la biblioteca de la red convolucional.",
         "Instala torch y torchvision (versión CPU); ver manual técnico."],
        ["«No se encontró el conjunto MNIST».", "No se ha descargado MNIST.",
         "Entrena la CNN una vez con internet; se descarga sola (unos 60 MB)."],
        ["La primera predicción tarda unos segundos.", f"Se carga el modelo del bosque ({rf['tamano_modelo_mb']:.0f} MB).",
         "Es normal; las siguientes son inmediatas."],
        ["Una actividad aparece «Desactualizada».", "Se regeneraron los datos después de entrenarla.",
         "Vuelve a ejecutarla o usa <b>Ejecutar todo</b>."],
        ["El lector confunde un dígito.", "Trazo muy pequeño, cortado o con estilo poco común.",
         "Dibuja más grande y centrado; limpia la casilla y repite."],
        ["El proceso se detiene con muchos envíos.", "Memoria insuficiente.", "Usa menos envíos (por ejemplo 500,000)."],
        ["Usuarios: «Sin conexión con MongoDB… Faltan MONGO_USER…».", "No se configuró la conexión a Atlas.",
         f"Quien administra el sistema debe crear el archivo {C('.env')} a partir de {C('.env.example')}."],
        ["Usuarios: «No se pudo consultar MongoDB Atlas».", "Sin internet o tu red no está autorizada en Atlas.",
         "Revisa la conexión; en Atlas, agrega tu IP en <b>Network Access</b>."],
        ["La carga de usuarios se detuvo a la mitad.", "Se perdió la conexión durante la carga.",
         "Vuelve a pulsar el botón: continúa desde el último usuario guardado."],
        ["«…se pasaría del límite de seguridad…».", "El clúster gratuito está casi lleno.",
         "Libera espacio en Atlas o usa un clúster con más capacidad."],
    ], [0.3, 0.32, 0.38], titulo="Problemas frecuentes")

    # ------------------------------------------------------------------ 12
    h += capitulo(12, "Glosario", "Términos usados en la interfaz y en este manual.")
    h += tabla(["Término", "Definición"], [
        ["AUC ROC", "Área bajo la curva ROC. Mide la capacidad de un modelo para ordenar los casos positivos por "
                    "encima de los negativos (0.5 = azar, 1 = perfecto)."],
        ["Centroide", "Punto promedio de un cluster; representa al envío «típico» del grupo."],
        ["Cluster", "Grupo de envíos parecidos formado por K-Means."],
        ["CNN", "Red neuronal convolucional: red especializada en imágenes que aprende a detectar trazos y formas."],
        ["Época", "Una pasada completa de la red por las 60,000 imágenes de entrenamiento."],
        ["Exactitud", "Porcentaje de predicciones correctas."],
        ["Estandarizar (σ)", "Expresar una variable en desviaciones estándar respecto a su media para comparar "
                             "variables con unidades distintas."],
        ["K-Means", "Algoritmo que agrupa datos en k clusters minimizando la distancia a su centroide."],
        ["Línea base", "Resultado de una estrategia trivial (siempre decir «retraso») que el modelo debe superar."],
        ["Colección", "Conjunto de documentos de MongoDB; los usuarios están en la colección «usuarios»."],
        ["Documento", "Registro de MongoDB con sus campos (nombre, correo, tipo…); equivale a una fila."],
        ["Folio", "Identificador único de cada usuario, de USR-000001 a USR-100000."],
        ["Índice", "Estructura que permite a MongoDB encontrar y ordenar documentos sin revisarlos todos."],
        ["Matriz de confusión", "Tabla que cruza las clases reales con las predichas."],
        ["MNIST", "Conjunto público de 70,000 imágenes de dígitos escritos a mano (28 × 28 píxeles)."],
        ["MongoDB Atlas", "Servicio de base de datos en la nube donde se guardan los usuarios."],
        ["PCA", "Análisis de componentes principales: resume varias variables en pocas dimensiones."],
        ["Precisión", "De los casos marcados como positivos, porcentaje que realmente lo era."],
        ["Random Forest", "Conjunto de árboles de decisión; la predicción promedia lo que calcula cada árbol."],
        ["Recall", "De los casos positivos reales, porcentaje que el modelo detectó."],
        ["Semilla", "Número que fija los sorteos aleatorios para obtener siempre los mismos datos (42)."],
        ["Sigmoide", "Función que convierte cualquier número en una probabilidad entre 0 y 1."],
        ["Silueta", "Medida de −1 a 1 de qué tan bien separado está cada punto de los otros clusters."],
    ], [0.22, 0.78])
    return h
