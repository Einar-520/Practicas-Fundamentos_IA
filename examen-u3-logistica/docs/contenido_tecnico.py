"""Contenido del manual técnico."""
from __future__ import annotations

import inspect
import json
import textwrap
from math import ceil

from plantilla_pdf import (AMBAR, AZUL, MORADO, SUAVE, VERDE, C, Contador, P, capitulo, codigo, diagrama_capas,
                           diagrama_carga, diagrama_cnn, diagrama_flujo, diagrama_secuencia, figura, nota, num, pct,
                           seccion, subseccion, tabla, tarjetas, vinetas)


def fuente(objeto) -> str:
    return textwrap.dedent(inspect.getsource(objeto)).strip()


def contenido(m: dict, cfg, contexto: dict) -> list:
    from logistica import agrupamiento, generacion_datos, red_convolucional, usuarios, verificacion
    from web import rutas as rutas_web

    d, rf, km, red, ver = m["datos"], m["random_forest"], m["kmeans"], m.get("cnn", {}), m["verificacion"]
    us = m.get("usuarios")
    res = contexto["resultados"]
    versiones = contexto["versiones"]
    h = []

    # ------------------------------------------------------------------ 1
    h += capitulo(1, "Introducción", "Descripción técnica del Sistema Inteligente de Distribución: arquitectura, "
                  "módulos, modelos, carga de usuarios en MongoDB Atlas, interfaz web, instalación, pruebas y "
                  "resultados medidos.")
    h += seccion("1.1 Objetivo del documento")
    h.append(P("Este manual está dirigido a quien instale, mantenga o extienda el sistema. Describe cómo se "
               "transformó el programa del examen en una aplicación modular, qué hace cada componente, qué "
               "decisiones de diseño se tomaron y cómo verificar que todo funciona. Las cifras provienen de la "
               f"ejecución con {num(d['total'])} envíos registrada en {C('resultados/metricas.json')}."))
    h += seccion("1.2 Del programa original al sistema modular")
    h.append(P(f"El profesor entregó {C('p28examenunidad3.py')}, un solo archivo organizado en seis bloques, con la "
               "instrucción de modificarlo y <b>dividirlo en módulos independientes</b>. El archivo se conserva sin "
               f"cambios en {C('original/')} como referencia. Cada bloque se convirtió en un módulo del paquete "
               f"{C('logistica')}:"))
    h += tabla(["Bloque del original", "Módulo", "Responsabilidad"], [
        ["1 · Configuración general", C("configuracion.py"), "Constantes, semilla, rutas e hiperparámetros."],
        ["2 · Actividad 1: datos", C("generacion_datos.py"), "Simulación de envíos con la regla sigmoide."],
        ["3 · Actividad 2: Random Forest", C("bosque_aleatorio.py"), "Entrenamiento, evaluación y predicción."],
        ["4 · Actividad 3: K-Means", C("agrupamiento.py"), "Segmentación, silueta, codo, PCA y nombres."],
        ["5 · Actividad 4: CNN", C("red_convolucional.py"), "Red de PyTorch y lectura de dígitos dibujados."],
        ["6 · Actividad 5: verificación", C("verificacion.py"), "Los 4 assert originales y 12 comprobaciones más."],
        ["(nuevo)", C("usuarios.py"), f"{num(cfg.TOTAL_USUARIOS)} usuarios en MongoDB Atlas."],
        ["(nuevo)", C("pipeline.py"), "Orquestación y tareas en segundo plano."],
        ["(nuevo)", C("almacen.py") + ", " + C("graficas.py"), "Persistencia de métricas y gráficas."],
        ["(nuevo)", C("web/") + ", " + C("app.py"), "Interfaz web en Flask."],
    ], [0.3, 0.3, 0.4], titulo="Correspondencia entre el original y los módulos")
    h.append(P("Se conservaron sin cambios la semilla 42, el millón de envíos, la fórmula de la puntuación de riesgo, "
               "los hiperparámetros del Random Forest y del K-Means, la arquitectura de la CNN y los cuatro "
               f"{C('assert')} finales. Con la misma semilla se obtienen <b>exactamente los mismos datos</b> que con el "
               "original (lo comprueba una prueba automática)."))
    h += tabla(["Se agregó", "Para qué"], [
        ["AUC, curva ROC y reporte por clase", "Evaluar bien un problema con 91 % de una clase."],
        ["Silueta, método del codo, PCA y nombres de clusters", "Justificar k = 3 e interpretar los segmentos."],
        ["Lector de código postal", "Aplicar la CNN al caso de la empresa con dígitos dibujados en la web."],
        ["Predicción individual con explicación", "Usar el Random Forest para un envío y explicar el riesgo."],
        ["12 comprobaciones adicionales", "Rangos, reproducibilidad, modelos guardados y métricas mínimas."],
        [f"{num(cfg.TOTAL_USUARIOS)} usuarios en MongoDB Atlas", "Carga masiva por bloques, reanudable y consultable desde la web."],
        ["Interfaz web, pruebas y manuales", "Uso sin programar, calidad verificable y documentación."],
    ], [0.42, 0.58])
    h += seccion("1.3 Tecnologías")
    h += tabla(["Biblioteca", "Versión", "Uso en el sistema"], [
        ["Python", versiones["python"], "Lenguaje de todo el sistema."],
        ["NumPy", versiones["numpy"], "Generación aleatoria y cálculo vectorial."],
        ["pandas", versiones["pandas"], "DataFrame de envíos, CSV y estadísticas."],
        ["scikit-learn", versiones["scikit-learn"], "RandomForestClassifier, KMeans, StandardScaler, PCA y métricas."],
        ["PyTorch / torchvision", versiones["torch"], "CNN, MNIST y entrenamiento en CPU."],
        ["matplotlib / seaborn", versiones["matplotlib"], "Gráficas PNG con el backend Agg."],
        ["joblib", versiones["joblib"], "Serialización comprimida de los modelos de scikit-learn."],
        ["Pillow", versiones["pillow"], "Decodificación y preprocesamiento de los dígitos dibujados."],
        ["Flask", versiones["flask"], "Servidor web, plantillas Jinja y API JSON."],
        ["pymongo / python-dotenv", versiones["pymongo"], "Conexión a MongoDB Atlas y lectura del archivo .env."],
        ["MongoDB Atlas", (us or {}).get("servidor", "—").split("-")[0] if us else "—",
         "Base de datos en la nube (plan gratuito M0) con los usuarios."],
        ["reportlab", versiones["reportlab"], "Generación de estos manuales en PDF."],
    ], [0.24, 0.16, 0.6], titulo="Bibliotecas y versiones usadas")

    # ------------------------------------------------------------------ 2
    h += capitulo(2, "Arquitectura", "Arquitectura en capas: la presentación depende de la orquestación, que "
                  "depende de los modelos, que solo usan los módulos de soporte.")
    h += seccion("2.1 Vista en capas")
    h.append(diagrama_capas([
        ("Presentación", ["web/rutas.py", "templates/", "static/", "app.py", "main.py"], AZUL, "web y consola"),
        ("Orquestación", ["pipeline.py"], MORADO, "actividades y tareas"),
        ("Modelos", ["generacion_datos", "bosque_aleatorio", "agrupamiento", "red_convolucional", "verificacion",
                     "usuarios"], VERDE, "un módulo por actividad"),
        ("Soporte", ["configuracion.py", "almacen.py", "graficas.py"], AMBAR, "sin lógica de negocio"),
        ("Datos", ["datos/", "modelos/", "resultados/", "MongoDB Atlas"], SUAVE, "archivos locales y nube"),
    ]))
    Contador.figuras += 1
    h.append(P(f"Figura {Contador.figuras}. Capas del sistema y módulos que las forman.", "pie"))
    h += tabla(["Capa", "Responsabilidad", "Regla de dependencia"], [
        ["Presentación", "Recibir peticiones, validar entradas y mostrar resultados.", "Usa orquestación y modelos; nunca entrena directamente."],
        ["Orquestación", "Ejecutar actividades en orden y en segundo plano.", "Llama a los módulos de modelos."],
        ["Modelos", "Generar datos, entrenar, evaluar y predecir.", "Solo dependen de soporte; no conocen Flask."],
        ["Soporte", "Configuración, persistencia y gráficas.", "No dependen de ninguna otra capa."],
    ], [0.18, 0.42, 0.40])
    h += seccion("2.2 Flujo de datos")
    h.append(diagrama_flujo([
        ("1 · Generación\nde datos", ["envios_logistica.csv", "distribucion_*.png"]),
        ("2 · Random\nForest", ["random_forest.joblib", "matriz_confusion.png", "curva_roc.png"]),
        ("3 · K-Means", ["kmeans.joblib", "escalador.joblib", "envios_segmentados.csv"]),
        ("4 · Red\nconvolucional", ["cnn_logistica.pth", "entrenamiento_cnn.png"]),
        ("5 · Verificación", ["sección «verificacion»"]),
    ]))
    Contador.figuras += 1
    h.append(P(f"Figura {Contador.figuras}. Flujo de datos entre actividades, archivos generados e interfaz web.", "pie"))
    h.append(P(f"{C('ejecutar_todo')} pasa el DataFrame en memoria de una actividad a la siguiente para no releer "
               f"el CSV de {d['tamano_csv_mb']:.0f} MB. Cuando una actividad se ejecuta sola, lee los archivos de la "
               f"anterior. Cada actividad escribe su sección en {C('metricas.json')}: es el contrato entre el "
               "entrenamiento y la interfaz, que solo lee resultados ya calculados."))
    h += seccion("2.3 Estructura de carpetas")
    h.append(codigo("""
examen-u3-logistica/
├── main.py                 consola: las 5 actividades (como el original)
├── app.py                  servidor web Flask
├── ejecutar.sh             web | consola | usuarios | pruebas | manuales
├── .env.example            plantilla de la conexión a MongoDB Atlas (.env no se versiona)
├── logistica/              paquete con la lógica (sin dependencias de Flask)
│   ├── configuracion.py    almacen.py    graficas.py
│   ├── generacion_datos.py bosque_aleatorio.py  agrupamiento.py
│   ├── red_convolucional.py verificacion.py      pipeline.py
│   └── usuarios.py         100,000 usuarios en MongoDB Atlas
├── web/
│   ├── __init__.py         crear_app(): configuración, seguridad y filtros
│   ├── rutas.py            páginas, API JSON y archivos
│   ├── templates/          base, macros y una plantilla por sección
│   └── static/             estilos.css, app.js, marca.svg
├── tests/                  unittest: generación, modelos, CNN, usuarios y web
├── docs/                   manuales PDF, generador, capturas y script de capturas
├── original/               p28examenunidad3.py sin cambios
├── datos/                  envios_logistica.csv, MNIST/         (no se versiona)
├── modelos/                *.joblib, cnn_logistica.pth           (no se versiona)
└── resultados/             metricas.json, *.png, *.csv
""", "Árbol del proyecto"))
    h += seccion("2.4 Decisiones de diseño")
    h += tabla(["Decisión", "Motivo"], [
        [f"Rutas inyectables ({C('Rutas')}, dataclass)", "Las pruebas entrenan en una carpeta temporal sin tocar los "
                                                         "datos reales; LOGISTICA_BASE permite moverlos."],
        [f"{C('metricas.json')} como contrato", "La web no reentrena para mostrar resultados y los manuales citan las "
                                                "mismas cifras."],
        ["PyTorch opcional", f"Se importa solo al usar la CNN; {C('torch_disponible()')} usa find_spec para no "
                             "cargarlo (tarda segundos) al mostrar páginas."],
        ["Hilos en lugar de una cola externa", "Una tarea a la vez es suficiente; no requiere Redis ni Celery."],
        ["Plantillas Jinja y JavaScript sin librerías", "Permite una CSP estricta (solo 'self') y funciona sin internet."],
        ["Backend Agg de matplotlib", "WSL no tiene pantalla; las gráficas se guardan como PNG."],
        ["RandomState(42) con el orden original", "Reproduce bit a bit los datos del programa del profesor."],
        ["Cachés por fecha de modificación", "Modelos y CSV se cargan una vez y se recargan solos si cambian."],
        ["Un MongoClient por proceso", "Abrir la conexión TLS con Atlas tarda; el cliente se reutiliza en cada consulta."],
        [f"Folio único e {C('insert_many(ordered=False)')}", "La carga se puede repetir o reanudar sin duplicar usuarios."],
    ], [0.36, 0.64])

    # ------------------------------------------------------------------ 3
    h += capitulo(3, "Configuración y persistencia", "Módulos de soporte: constantes, rutas, almacenamiento de "
                  "métricas y gráficas.")
    h += seccion("3.1 configuracion.py")
    h += tabla(["Constante", "Valor", "Uso"], [
        [C("SEMILLA"), str(cfg.SEMILLA), "Semilla de NumPy, scikit-learn y PyTorch."],
        [C("TOTAL_ENVIOS"), num(cfg.TOTAL_ENVIOS), f"Envíos por omisión (límites {num(cfg.MINIMO_ENVIOS)} a {num(cfg.MAXIMO_ENVIOS)})."],
        [C("VARIABLES"), ", ".join(cfg.VARIABLES), "Columnas de entrada de los modelos."],
        [C("INTERCEPTO / COEFICIENTES"), f"{cfg.INTERCEPTO} / (coef., centro, escala)", "Regla de generación."],
        [C("PARAMETROS_RF"), "100 árboles, profundidad 18…", "Hiperparámetros del Random Forest."],
        [C("N_CLUSTERS / N_INIT"), f"{cfg.N_CLUSTERS} / {cfg.N_INIT}", "Clusters e inicializaciones de K-Means."],
        [C("MUESTRA_SILUETA / _CODO / _GRAFICA"), f"{num(cfg.MUESTRA_SILUETA)} / {num(cfg.MUESTRA_CODO)} / {num(cfg.MUESTRA_GRAFICA)}",
         "Muestras para métricas costosas y gráficas."],
        [C("EPOCAS_CNN / TASA_APRENDIZAJE"), f"{cfg.EPOCAS_CNN} / {cfg.TASA_APRENDIZAJE}", "Entrenamiento de la CNN."],
        [C("MEDIA_MNIST / DESVIACION_MNIST"), f"{cfg.MEDIA_MNIST} / {cfg.DESVIACION_MNIST}", "Normalización de las imágenes."],
        [C("PUERTO"), str(cfg.PUERTO), "Puerto de la interfaz web."],
        [C("TOTAL_USUARIOS / BLOQUE_USUARIOS"), f"{num(cfg.TOTAL_USUARIOS)} / {num(cfg.BLOQUE_USUARIOS)}",
         "Usuarios a insertar y documentos por insert_many."],
        [C("BASE_MONGO / COLECCION_USUARIOS"), f"{cfg.BASE_MONGO} / {cfg.COLECCION_USUARIOS}", "Destino en Atlas."],
        [C("LIMITE_ATLAS_MB / BYTES_POR_USUARIO"), f"{cfg.LIMITE_ATLAS_MB} / {cfg.BYTES_POR_USUARIO}",
         "Límite de seguridad del clúster y estimación por usuario."],
    ], [0.34, 0.26, 0.40], titulo="Constantes principales")
    h.append(subseccion("Variables de entorno"))
    h += tabla(["Variable", "Por omisión", "Efecto"], [
        [C("LOGISTICA_ENVIOS"), "1000000", "Envíos generados por omisión."],
        [C("LOGISTICA_EPOCAS"), "5", "Épocas de la CNN."],
        [C("LOGISTICA_CNN"), "1", "Con 0 se omite la Actividad 4."],
        [C("LOGISTICA_BASE"), "carpeta del proyecto", "Ubicación de datos/, modelos/ y resultados/."],
        [C("LOGISTICA_MNIST"), "datos/MNIST", "Carpeta del conjunto MNIST."],
        [C("LOGISTICA_PUERTO / _HOST"), "5310 / 127.0.0.1", "Dirección del servidor web."],
        [C("SECRET_KEY"), "aleatoria al iniciar", "Clave de la sesión de Flask (fíjala en producción)."],
        [C("LOGISTICA_PYTHON"), "—", f"Intérprete que usa {C('ejecutar.sh')}."],
        [C("MONGO_USER / _PASSWORD / _CLUSTER"), "en .env", "Datos de conexión a MongoDB Atlas."],
        [C("MONGODB_URI"), "—", "Cadena completa; si existe, reemplaza a las tres anteriores."],
        [C("LOGISTICA_DB"), "logistica_ia", "Base de datos de los usuarios."],
    ], [0.34, 0.24, 0.42])
    h += seccion("3.2 almacen.py: métricas y caché")
    h.append(vinetas([
        f"{C('guardar_seccion(nombre, contenido)')} lee {C('metricas.json')}, reemplaza la sección, agrega la fecha "
        f"{C('actualizado')} y escribe en un archivo temporal que luego reemplaza al original. La escritura es "
        f"atómica y está protegida con un {C('RLock')}: la web nunca lee un JSON a medias.",
        f"{C('_convertir')} transforma arreglos y escalares de NumPy en tipos de JSON y los valores no finitos en null.",
        f"{C('leer_csv')} guarda el DataFrame en caché con la clave (ruta, fecha de modificación); si el archivo cambia, "
        "se vuelve a leer.",
    ]))
    h.append(codigo("""
{
  "datos":         {"total": 1000000, "porcentaje_retrasos": 91.14, "describe": {...}, ...},
  "random_forest": {"accuracy": 0.9107, "auc": 0.9638, "matriz_confusion": [...], ...},
  "kmeans":        {"silueta": 0.138, "perfil": [...], "nombres": [...], "codo": {...}, ...},
  "cnn":           {"exactitud": 0.9909, "perdidas": [...], "matriz_confusion": [...], ...},
  "verificacion":  {"comprobaciones": [...], "correctas": 16, "total": 16, ...},
  "entorno":       {"versiones": {...}, "segundos_total": 472.3, "memoria_max_gb": 2.6, ...},
  "usuarios":      {"lote_total": 100000, "segundos": 111.5, "por_tipo": [...], ...}
}
Cada sección incluye además "actualizado": la fecha en que se calculó.""",
                    "Estructura de resultados/metricas.json (resumida)"))
    h += seccion("3.3 graficas.py")
    h.append(P("Todas las gráficas usan la paleta de la interfaz y se guardan en PNG a 130 dpi. Se generan con "
               "muestras cuando el conjunto es grande, para que el archivo sea ligero y legible:"))
    h += tabla(["Archivo", "Act.", "Contenido"], [
        [C("distribucion_retrasos.png"), "1", "Barras de envíos a tiempo y retrasados."],
        [C("distribuciones_variables.png"), "1", "Histogramas (100,000 envíos) y % de retraso por distancia."],
        [C("matriz_confusion.png") + ", " + C("curva_roc.png"), "2", "Evaluación del Random Forest."],
        [C("importancia_variables.png"), "2", "Importancia de Gini de cada variable."],
        [C("segmentacion_*.png"), "3", "Dispersión por cluster (distancia–peso, variables que separan, PCA)."],
        [C("metodo_codo.png"), "3", "Inercia para k = 1 a 8."],
        [C("entrenamiento_cnn.png"), "4", "Pérdida y exactitud por época."],
        [C("matriz_confusion_cnn.png") + ", " + C("muestras_cnn.png"), "4", "Evaluación y ejemplos de la CNN."],
    ], [0.48, 0.08, 0.44])

    # ------------------------------------------------------------------ 4
    h += capitulo(4, "Actividad 1 · Generación de datos", "Simulación reproducible de envíos con la regla "
                  "logística del programa original.")
    h += seccion("4.1 Modelo de generación")
    h.append(P("Cada envío tiene cinco variables independientes con distribución uniforme. Una puntuación lineal "
               "centrada mide el riesgo, la función sigmoide la convierte en probabilidad y un número aleatorio "
               "uniforme decide el resultado:"))
    h.append(codigo("""
puntuacion = -3.8 + 0.85·(d/100) + 0.32·(t - 5) + 0.55·(p - 2) + 0.08·((w - 20)/5) + 0.18·(k - 2)
P(retraso) = 1 / (1 + exp(-puntuacion))
retraso    = 1  si  U(0, 1) < P(retraso),  0 en otro caso"""))
    h.append(P(f"En el código, la fórmula se expresa como {C('INTERCEPTO + Σ coeficiente · (x − centro) / escala')} "
               f"con los valores de {C('COEFICIENTES')}; así la misma definición sirve para generar, para explicar una "
               "predicción en la web y para las pruebas."))
    h.append(codigo(fuente(generacion_datos.generar), "logistica/generacion_datos.py · generar()"))
    h.append(nota(f"{C('np.random.RandomState(42)')} produce la misma secuencia que {C('np.random.seed(42)')} del "
                  "original siempre que los sorteos se hagan en el mismo orden: distancia, peso, tráfico, preparación, "
                  "paquetes y, al final, el número uniforme del retraso.", "info"))
    h += seccion("4.2 Resultados con 1,000,000 de envíos")
    h.append(tarjetas([("Envíos", num(d["total"]), "semilla 42"),
                       ("Con retraso", num(d["distribucion"]["1"]), f"{d['porcentaje_retrasos']:.2f} %"),
                       ("A tiempo", num(d["distribucion"]["0"]), f"{100 - d['porcentaje_retrasos']:.2f} %"),
                       ("Probabilidad media", pct(d["probabilidad_media"]), "de la sigmoide"),
                       ("Tiempo", f"{d['segundos_total']:.1f} s", f"generación {d['segundos_generacion']:.2f} s")]))
    filas = []
    for variable in cfg.VARIABLES:
        s = d["describe"][variable]
        filas.append([C(variable), f"{s['mean']:.3f}", f"{s['std']:.3f}", f"{s['min']:.2f}", f"{s['50%']:.2f}", f"{s['max']:.2f}"])
    h += tabla(["Variable", "Media", "Desv. est.", "Mínimo", "Mediana", "Máximo"], filas,
               [0.3, 0.14, 0.14, 0.14, 0.14, 0.14], numericas=(1, 2, 3, 4, 5), titulo="Estadísticas descriptivas")
    h.append(figura(res / "distribuciones_variables.png", "Distribución de las variables y porcentaje de retraso "
                    "por tramo de distancia."))
    h.append(P(f"El CSV ocupa {d['tamano_csv_mb']:.1f} MB y el DataFrame {d['memoria_mb']:.1f} MB en memoria. La "
               f"proporción de retrasos ({d['porcentaje_retrasos']:.2f} %) coincide con la probabilidad media teórica "
               f"({pct(d['probabilidad_media'])}), lo que confirma que la simulación sigue la regla."))

    # ------------------------------------------------------------------ 5
    h += capitulo(5, "Actividad 2 · Random Forest", "Clasificación supervisada del retraso con los "
                  "hiperparámetros del programa original.")
    h += seccion("5.1 Entrenamiento")
    h.append(P(f"Los envíos se dividen 80/20 con {C('train_test_split(stratify=y, random_state=42)')}: "
               f"{num(rf['entrenamiento'])} para entrenar y {num(rf['prueba'])} para evaluar, con la misma proporción "
               "de retrasos en ambos conjuntos."))
    explicacion = {"n_estimators": "Número de árboles que votan.", "max_depth": "Profundidad máxima de cada árbol.",
                   "min_samples_split": "Mínimo de envíos para dividir un nodo.",
                   "min_samples_leaf": "Mínimo de envíos en cada hoja (evita sobreajuste).",
                   "class_weight": "Pondera las clases como si estuvieran equilibradas.",
                   "random_state": "Reproducibilidad.", "n_jobs": "Usa todos los núcleos."}
    h += tabla(["Hiperparámetro", "Valor", "Efecto"],
               [[C(k), str(v), explicacion.get(k, "")] for k, v in rf["parametros"].items()], [0.3, 0.16, 0.54])
    h.append(P(f"El bosque resultante tiene {num(rf['nodos_totales'])} nodos (profundidad media "
               f"{rf['profundidad_media']:.1f}) y se entrenó en {rf['segundos_entrenamiento']:.1f} s. Se guarda con "
               f"{C('joblib.dump(compress=3)')} ({rf['tamano_modelo_mb']:.1f} MB)."))
    h += seccion("5.2 Evaluación")
    h.append(tarjetas([("Exactitud", pct(rf["accuracy"]), f"línea base {pct(rf['linea_base'])}"),
                       ("Precisión", pct(rf["precision"]), "clase retraso"),
                       ("Recall", pct(rf["recall"]), "clase retraso"),
                       ("F1", f"{rf['f1']:.4f}", "clase retraso"),
                       ("AUC ROC", f"{rf['auc']:.4f}", "probabilidades")]))
    filas = []
    for clase in cfg.ETIQUETAS_CLASE + ["macro avg", "weighted avg"]:
        r = rf["reporte"][clase]
        nombre = {"macro avg": "Promedio macro", "weighted avg": "Promedio ponderado"}.get(clase, clase)
        filas.append([nombre, f"{r['precision']:.4f}", f"{r['recall']:.4f}", f"{r['f1-score']:.4f}", num(r["support"])])
    h += tabla(["Clase", "Precisión", "Recall", "F1", "Soporte"], filas, [0.32, 0.17, 0.17, 0.17, 0.17],
               numericas=(1, 2, 3, 4), titulo="Reporte de clasificación (conjunto de prueba)")
    mc = rf["matriz_confusion"]
    balanceado = C('class_weight="balanced"')
    h.append(P(f"La exactitud ({pct(rf['accuracy'])}) es casi igual a la línea base, pero eso no significa que el "
               f"modelo no aprenda: el AUC de {rf['auc']:.4f} muestra que ordena muy bien los envíos por riesgo. Con "
               f"{balanceado} el bosque sacrifica algo de recall en la clase "
               f"mayoritaria para detectar {pct(rf['reporte']['A tiempo']['recall'], 1)} de los envíos a tiempo "
               f"({num(mc[0][0])} de {num(mc[0][0] + mc[0][1])}); sin esa ponderación casi nunca predeciría «a tiempo»."))
    h.append(figura(res / "matriz_confusion.png", "Matriz de confusión del Random Forest (200,000 envíos de prueba).", ancho=0.62))
    h.append(figura(res / "curva_roc.png", "Curva ROC del Random Forest.", ancho=0.62))
    h += seccion("5.3 Importancia de las variables")
    filas = []
    for fila in rf["importancias"]:
        coef, centro, escala = cfg.COEFICIENTES[fila["variable"]]
        minimo, maximo, _ = cfg.RANGOS[fila["variable"]]
        filas.append([cfg.DESCRIPCION_VARIABLES[fila["variable"]][0], pct(fila["importancia"]), str(coef),
                      f"{coef * (maximo - minimo) / escala:.2f}"])
    h += tabla(["Variable", "Importancia (Gini)", "Coeficiente", "Rango de aporte a la puntuación"], filas,
               [0.25, 0.22, 0.18, 0.35], numericas=(1, 2, 3), titulo="Importancia aprendida frente a la regla de generación")
    h.append(P("El orden de importancia que aprendió el bosque coincide con el orden del <b>rango de aporte</b> de "
               "cada variable en la regla (coeficiente × rango ÷ escala): la distancia domina porque puede sumar hasta "
               "12.7 puntos, mientras que el peso aporta menos de uno. El modelo descubrió la estructura real de los "
               "datos sin conocer la fórmula."))
    h += seccion("5.4 Predicción individual y probabilidad ajustada")
    h.append(P(f"{C('predecir(registros)')} devuelve la probabilidad ({C('predict_proba')}), la clase con umbral 0.5 y "
               "la fracción de árboles que votan «retraso». Como el entrenamiento usó pesos equilibrados, la probabilidad "
               "equivale a un escenario 50/50. La web la corrige a la proporción real π con la regla de Bayes sobre "
               "los momios:"))
    h.append(codigo(fuente(rutas_web.ajustar_a_proporcion), "web/rutas.py · ajustar_a_proporcion()"))
    h.append(P("La API también calcula el aporte de cada variable a la puntuación de la regla (explicación del riesgo), "
               "el cluster más cercano de K-Means y dos acciones sugeridas para las variables que más empujan el riesgo "
               "cuando el modelo predice retraso."))

    # ------------------------------------------------------------------ 6
    h += capitulo(6, "Actividad 3 · K-Means", "Segmentación no supervisada de los envíos y su interpretación.")
    h += seccion("6.1 Entrenamiento")
    h.append(vinetas([
        f"Las cinco variables se estandarizan con {C('StandardScaler')} (media 0, desviación 1); sin esto, la "
        "distancia (hasta 1,500) dominaría sobre el tráfico (1 a 10).",
        f"{C('KMeans(n_clusters=3, n_init=10, random_state=42)')} se ajusta con los {num(km['envios'])} envíos y la "
        "columna «retraso» se excluye: solo se usa después para describir los grupos.",
        f"Converge en {km['iteraciones']} iteraciones con inercia {num(km['inercia'])} en {km['segundos_entrenamiento']:.1f} s.",
        f"Se guardan {C('kmeans.joblib')}, {C('escalador.joblib')} y {C('envios_segmentados.csv')} (envíos con su cluster).",
    ]))
    h += seccion("6.2 Evaluación")
    h += tabla(["Medida", "Valor", "Cálculo"], [
        ["Coeficiente de silueta", f"{km['silueta']:.3f}", f"Muestra de {num(cfg.MUESTRA_SILUETA)} envíos (el cálculo es cuadrático)."],
        ["Método del codo", "k = 1 a 8", f"Muestra de {num(cfg.MUESTRA_CODO)} envíos con n_init = 3."],
        ["Varianza en 2 componentes PCA", pct(sum(km["pca_varianza"]), 1), "PCA sobre los datos estandarizados."],
        ["Variables que más separan", ", ".join(km["variables_separacion"]), "Mayor rango entre centroides estandarizados."],
    ], [0.3, 0.17, 0.53])
    h.append(P("La silueta es baja porque las cinco variables son uniformes e independientes: no existen grupos "
               "naturales y el codo no tiene un quiebre marcado. K-Means divide el espacio en regiones útiles para "
               "tomar decisiones, y la proyección PCA retiene solo "
               f"{pct(sum(km['pca_varianza']), 1)} de la varianza, como se espera con variables no correlacionadas."))
    h += seccion("6.3 Nombres automáticos de los segmentos")
    h.append(P("Como los centroides están estandarizados, su valor en cada variable indica cuántas desviaciones "
               "estándar se aleja del promedio. El nombre combina las dos variables con mayor |z| que superen 0.45:"))
    h.append(codigo(fuente(agrupamiento.nombrar_clusters), "logistica/agrupamiento.py · nombrar_clusters()"))
    filas = []
    for p_, z in zip(km["perfil"], km["centros_estandarizados"]):
        filas.append([str(int(p_["cluster"])), p_["nombre"], num(p_["envios"]), f"{p_['porcentaje_retrasos']:.1f} %",
                      *[f"{v:+.2f}" for v in z]])
    h += tabla(["k", "Nombre", "Envíos", "Retrasos", "z dist.", "z peso", "z tráf.", "z prep.", "z paq."], filas,
               [0.05, 0.25, 0.11, 0.13, 0.092, 0.092, 0.092, 0.092, 0.092], numericas=(2, 3, 4, 5, 6, 7, 8),
               titulo="Perfiles de los clusters (centroides estandarizados)")
    h.append(figura(res / "segmentacion_separacion.png", "Clusters en el plano de las dos variables que más los separan; "
                    "las variables enteras se desplazan ±0.3 para que los puntos no se encimen.", ancho=0.8))
    h.append(figura(res / "metodo_codo.png", "Método del codo con k = 1 a 8.", ancho=0.66))

    # ------------------------------------------------------------------ 7
    h += capitulo(7, "Actividad 4 · Red convolucional", "Reconocimiento de dígitos manuscritos con PyTorch y su "
                  "aplicación a códigos postales.")
    h += seccion("7.1 Arquitectura")
    h.append(diagrama_cnn())
    Contador.figuras += 1
    h.append(P(f"Figura {Contador.figuras}. Arquitectura de la red: forma del tensor después de cada capa.", "pie"))
    h.append(codigo(fuente(red_convolucional._crear_red), "logistica/red_convolucional.py · _crear_red()"))
    if red:
        h += seccion("7.2 Entrenamiento")
        h.append(P(f"Se entrena con las {num(red['entrenamiento'])} imágenes de MNIST, normalizadas con media "
                   f"{cfg.MEDIA_MNIST} y desviación {cfg.DESVIACION_MNIST}, en lotes de {cfg.LOTE_ENTRENAMIENTO} "
                   f"mezclados, con Adam (tasa {cfg.TASA_APRENDIZAJE}) y entropía cruzada, durante {red['epocas']} "
                   f"épocas en {red['dispositivo'].upper()} ({red['segundos_entrenamiento'] / 60:.1f} min)."))
        h += tabla(["Época", "Pérdida media", "Exactitud en entrenamiento"],
                   [[str(i + 1), f"{p:.4f}", pct(a)] for i, (p, a) in enumerate(zip(red["perdidas"], red["exactitud_entrenamiento"]))],
                   [0.2, 0.4, 0.4], numericas=(1, 2), titulo="Avance del entrenamiento")
        h.append(figura(res / "entrenamiento_cnn.png", "Pérdida y exactitud por época.", ancho=0.7))
        h += seccion("7.3 Evaluación")
        h.append(tarjetas([("Exactitud en prueba", pct(red["exactitud"]), f"{num(red['prueba'])} imágenes"),
                           ("Errores", num(red["errores"]), "imágenes mal clasificadas"),
                           ("Parámetros", num(red["parametros"]), "entrenables"),
                           ("Predicción del original", f"{red['prediccion_individual']['real']} → {red['prediccion_individual']['predicho']}",
                            "primera imagen de prueba")]))
        h += tabla(["Dígito"] + [str(i) for i in range(10)],
                   [["Exactitud"] + [f"{v * 100:.1f}" for v in red["exactitud_por_digito"]]],
                   [0.16] + [0.084] * 10, numericas=tuple(range(1, 11)), titulo="Exactitud por dígito (%)")
        if red.get("confusiones_frecuentes"):
            h.append(P("Confusiones más frecuentes: " + "; ".join(
                f"{c['real']} leído como {c['predicho']} ({c['veces']} veces)" for c in red["confusiones_frecuentes"]) + "."))
        h.append(figura(res / "matriz_confusion_cnn.png", "Matriz de confusión de la CNN con 10,000 imágenes de prueba.", ancho=0.68))
    h += seccion("7.4 Preprocesamiento de los dígitos dibujados")
    h.append(P("Un dígito dibujado en el navegador no se parece a MNIST: es negro sobre blanco, de cualquier tamaño y "
               f"posición. {C('preprocesar()')} reproduce el preprocesamiento con que se creó MNIST:"))
    h.append(vinetas([
        f"{C('decodificar_imagen')}: valida el base64, rechaza imágenes de más de 2 MB o 1 megapíxel, compone la "
        "transparencia sobre negro y convierte a escala de grises.",
        "Si el fondo es claro (media > 127) invierte los colores; elimina el ruido menor a 30.",
        "Recorta el rectángulo que contiene el trazo; si hay menos de 10 píxeles, la casilla se considera vacía.",
        "Escala el recorte para que su lado mayor mida 20 píxeles (LANCZOS) y lo coloca en un lienzo de 28 × 28.",
        "Desplaza la imagen para que su centro de masa quede en el centro, divide entre 255 y normaliza.",
    ], numeradas=True))
    h.append(nota(f"Los pesos se cargan con {C('torch.load(weights_only=True)')}, que solo acepta tensores, y la red "
                  "se guarda en caché mientras el archivo no cambie.", "info"))

    # ------------------------------------------------------------------ 8
    h += capitulo(8, "Actividad 5 · Verificación", "Comprobaciones automáticas de datos, modelos y métricas.")
    h.append(P(f"{C('verificar()')} evalúa cada comprobación por separado con {C('_comprobar')}: si una lanza una "
               "excepción, se registra como fallida con el mensaje y las demás continúan. En consola, "
               f"{C('afirmar()')} reproduce el comportamiento del original y lanza {C('AssertionError')} si alguna falla."))
    filas = [[f"{'<b>Original</b>' if c['original'] else 'Agregada'}", c["descripcion"], c["detalle"],
              "<font color='#1f7a5f'><b>Correcta</b></font>" if c["ok"] else "<font color='#b03c40'><b>Falló</b></font>"]
             for c in ver["comprobaciones"]]
    h += tabla(["Origen", "Comprobación", "Detalle obtenido", "Estado"], filas, [0.13, 0.44, 0.29, 0.14],
               titulo=f"Resultado de la verificación ({ver['correctas']} de {ver['total']} correctas)")
    h.append(P("Umbrales: " + ", ".join(f"{C(k)} ≥ {v}" for k, v in verificacion.UMBRALES.items()) +
               ". La comprobación de reproducibilidad vuelve a generar los datos con la semilla 42 y compara los "
               "primeros 1,000 registros."))

    # ------------------------------------------------------------------ 9
    h += capitulo(9, "Módulo de usuarios · MongoDB Atlas", f"Inserción masiva de {num(cfg.TOTAL_USUARIOS)} usuarios "
                  "en la nube: generación reproducible, carga por bloques, índices y consulta paginada.")
    h += seccion("9.1 Propósito")
    h.append(P("Además de las cinco actividades del examen, el sistema registra a los <b>usuarios</b> de la plataforma: "
               f"los clientes que mandan paquetes con la empresa. El módulo {C('logistica/usuarios.py')} genera "
               f"{num(cfg.TOTAL_USUARIOS)} usuarios, los inserta en la colección "
               f"{C(cfg.BASE_MONGO + '.' + cfg.COLECCION_USUARIOS)} de MongoDB Atlas, verifica la carga y ofrece la "
               "consulta paginada de la página Usuarios. No depende de Flask ni de los modelos: se ejecuta igual desde "
               "la consola, desde la web o desde las pruebas."))
    h += seccion("9.2 Modelo del documento")
    ejemplo = (us or {}).get("ejemplo") or usuarios.crear_usuario(0)
    h += tabla(["Campo", "Tipo", "Regla de generación"], [
        [C("folio"), "texto", "USR- y el número del usuario con 6 dígitos; índice único."],
        [C("nombre"), "texto", "Nombre y dos apellidos tomados de listas de 40."],
        [C("correo"), "texto", "nombre.apellido + número en un dominio reservado .example; índice único."],
        [C("telefono"), "texto", "Lada de la ciudad y dígitos aleatorios hasta completar 10."],
        [C("tipo"), "texto", "Particular 70 %, PyME 22 % o Corporativo 8 %."],
        [C("empresa"), "texto", "Solo PyME y Corporativo: giro y apellido (S.A. de C.V. en corporativos)."],
        [C("estado") + ", " + C("ciudad"), "texto", "20 ciudades, con más peso las más pobladas."],
        [C("envios_mes"), "entero", "Particular 0–6, PyME 5–60 y Corporativo 50–400."],
        [C("fecha_registro"), "fecha ISO", "Hasta 5 años antes del 1 de diciembre de 2026."],
        [C("activo"), "booleano", "Verdadero con probabilidad 88 %, 94 % o 98 % según el tipo."],
        [C("lote"), "texto", f"{C(cfg.LOTE_USUARIOS)}: identifica la carga para contarla o borrarla."],
    ], [0.26, 0.13, 0.61], titulo="Campos de cada usuario")
    h.append(nota("Los correos usan el dominio reservado <b>.example</b> (RFC 2606): ninguno puede pertenecer a una "
                  "persona real.", "info"))
    h.append(codigo(json.dumps(ejemplo, indent=2, ensure_ascii=False), "Documento USR-000001 tal como está en Atlas"))
    h += seccion("9.3 Generación reproducible")
    h.append(P(f"Cada usuario tiene su propio generador, {C('random.Random(42 · 1,000,003 + i)')}. Así el documento "
               "número <i>i</i> no depende del orden ni del tamaño de los bloques: si una carga se interrumpe, al "
               "repetirla se generan exactamente los mismos usuarios y el índice único descarta los que ya existen. "
               "La fecha de registro se calcula desde una fecha fija para que los datos no cambien según el día."))
    h.append(codigo(fuente(usuarios.crear_usuario), "logistica/usuarios.py · crear_usuario"))
    h += seccion("9.4 Inserción por bloques")
    indices = [opciones["name"] + (" (único)" if opciones.get("unique") else "") for _, opciones in usuarios.INDICES]
    h.append(diagrama_carga(num(cfg.TOTAL_USUARIOS), num(cfg.BLOQUE_USUARIOS),
                            ceil(cfg.TOTAL_USUARIOS / cfg.BLOQUE_USUARIOS), indices))
    Contador.figuras += 1
    h.append(P(f"Figura {Contador.figuras}. Carga masiva de usuarios en MongoDB Atlas.", "pie"))
    h.append(vinetas([
        "Conecta con un único MongoClient por proceso y mide el espacio del clúster con dbStats (datos + índices).",
        f"Crea los índices; {C('create_index')} no hace nada si ya existen.",
        "Cuenta los usuarios del lote y calcula desde qué folio continuar.",
        f"Si el espacio usado más el estimado ({cfg.BYTES_POR_USUARIO} bytes por usuario) supera "
        f"{cfg.LIMITE_ATLAS_MB} MB, se detiene sin insertar nada (el plan gratuito admite 512 MB).",
        f"Genera e inserta bloques de {num(cfg.BLOQUE_USUARIOS)} con {C('insert_many(ordered=False)')}: un viaje a "
        "Atlas por bloque en lugar de uno por usuario. Informa el avance de cada bloque.",
        f"Verifica el conteo final, resume con {C('aggregate')} y guarda la sección «usuarios» de {C('metricas.json')}.",
    ], numeradas=True))
    h += tabla(["Índice", "Campos", "Uso"], [
        [C("folio_unico"), "folio (único)", "Impide duplicados y ordena la consulta paginada."],
        [C("correo_unico"), "correo (único)", "Un correo por usuario."],
        [C("tipo_folio"), "tipo, folio", "Filtrar por tipo y ordenar sin hacerlo en memoria."],
        [C("lote"), "lote", "Contar o borrar solo los documentos de esta carga."],
    ], [0.22, 0.22, 0.56], titulo="Índices de la colección")
    h.append(codigo(fuente(usuarios.insertar_bloque), "logistica/usuarios.py · insertar_bloque"))
    h += seccion("9.5 Reanudación e idempotencia")
    h += tabla(["Situación", "Qué hace insertar()"], [
        ["Colección vacía", f"Inserta los {num(cfg.TOTAL_USUARIOS)} usuarios en {ceil(cfg.TOTAL_USUARIOS / cfg.BLOQUE_USUARIOS)} bloques."],
        ["Ya están todos", "No inserta; verifica el conteo y conserva la medición de la carga original."],
        ["Carga interrumpida (folios 1 a k)", "Continúa desde el folio k + 1."],
        ["Faltan usuarios en medio", "Repasa desde el inicio; Atlas rechaza los folios existentes (E11000) y entran los que faltan."],
        ["Espacio insuficiente", f"Lanza {C('RuntimeError')} antes de escribir."],
        ["Otro error de escritura", "Se propaga: la tarea termina con error y la bitácora muestra el motivo."],
    ], [0.34, 0.66])
    h += seccion("9.6 Consulta paginada")
    h.append(P(f"{C('buscar(col, texto, tipo, pagina)')} arma el filtro: el tipo se compara exacto; un texto con forma "
               f"de folio (USR-123) busca ese folio; cualquier otro texto se escapa con {C('re.escape')} y se busca sin "
               "distinguir mayúsculas en nombre, correo, ciudad, estado y empresa. Los resultados se ordenan por folio "
               f"(usa el índice) y se piden con {C('skip')} y {C('limit')} de {cfg.USUARIOS_POR_PAGINA} en "
               f"{cfg.USUARIOS_POR_PAGINA}. Sin filtros, el total sale de {C('estimated_document_count')}, que lee los "
               f"metadatos y responde al instante. {C('ventana_paginas')} decide qué números mostrar: la primera, la "
               "última y dos a cada lado de la actual."))
    h.append(nota("Una búsqueda de texto libre revisa todos los documentos (unos 0.3 s con 100,000). Para millones "
                  "de usuarios convendría un índice de Atlas Search.", "aviso"))
    if us:
        h += seccion("9.7 Resultados en Atlas")
        h.append(tarjetas([
            ("Usuarios en Atlas", num(us["lote_total"]), f"{us['base']}.{us['coleccion']}"),
            ("Tiempo de inserción", f"{us['segundos']:.1f} s", f"{us['bloques']} bloques de {num(us['bloque'])}"),
            ("Velocidad", f"{num(us['docs_por_segundo'])} docs/s", "plan gratuito M0"),
            ("Espacio del clúster", f"{us['uso_mb_despues']:.1f} MB", f"antes {us['uso_mb_antes']:.1f} MB de 512"),
        ]))
        total = us["total"]
        h += tabla(["Tipo", "Usuarios", "% del total", "Activos", "Envíos/mes"],
                   [[t["tipo"], num(t["usuarios"]), f"{t['usuarios'] / total * 100:.1f} %",
                     f"{t['activos'] / t['usuarios'] * 100:.1f} %", f"{t['envios_promedio']:.1f}"] for t in us["por_tipo"]],
                   [0.24, 0.19, 0.19, 0.19, 0.19], numericas=(1, 2, 3, 4), titulo="Usuarios por tipo (aggregate en Atlas)")
        h += tabla(["Estado", "Usuarios"], [[e["estado"], num(e["usuarios"])] for e in us["por_estado"]],
                   [0.6, 0.4], numericas=(1,), titulo="Estados con más usuarios")
        ocupado = us["uso_mb_despues"] - us["uso_mb_antes"]
        h.append(P(f"La carga ocupó {ocupado:.1f} MB entre datos e índices, unos {ocupado * 1024 ** 2 / total:.0f} bytes "
                   f"por usuario; con ese valor se estima el espacio antes de insertar. El plan gratuito limita la "
                   f"velocidad de escritura: {num(us['docs_por_segundo'])} documentos por segundo es el promedio de los "
                   f"{us['bloques']} bloques desde una conexión doméstica."))
        h.append(codigo(f"""
$ bash examen-u3-logistica/ejecutar.sh usuarios
Conectando con MongoDB (base {us['base']}, colección {us['coleccion']})…
Servidor MongoDB {us['servidor'].split('-')[0]} · espacio usado en el clúster: {us['uso_mb_antes']:.1f} MB de 512 MB
Índices listos: folio_unico, correo_unico, tipo_folio, lote.
  bloque  1/20 ·   5,000 / 100,000 usuarios · 794 docs/s
  …
  bloque 20/20 · 100,000 / 100,000 usuarios · {num(us['docs_por_segundo'])} docs/s
Verificación: {num(us['lote_total'])} usuarios del lote «{us['lote']}» en la colección.
Inserción terminada en {us['segundos']:.1f} s ({num(us['docs_por_segundo'])} docs/s).""", "Bitácora de la carga (resumida)"))
    else:
        h.append(nota(f"Todavía no hay resultados: ejecuta {C('ejecutar.sh usuarios')} y vuelve a generar este manual.",
                      "aviso"))

    # ------------------------------------------------------------------ 10
    h += capitulo(10, "Orquestación y tareas en segundo plano", "Cómo se ejecutan las actividades desde la consola "
                  "y desde la web.")
    h += seccion("10.1 pipeline.py")
    h += tabla(["Elemento", "Descripción"], [
        [C("ACTIVIDADES"), "Diccionario con número, nombre, tipo y archivos que prueban que cada actividad está completa."],
        [C("estado(rutas)"), "Para cada actividad: completa si tiene sección en metricas.json y existen sus archivos."],
        [C("ejecutar_actividad(clave, …)"), "Fija las semillas y ejecuta una actividad; lee los datos de disco si no se le pasan."],
        [C("ejecutar_todo(…)"), "Las cinco actividades en orden, pasando el DataFrame en memoria; omite la CNN sin PyTorch."],
        [C("Tarea"), "Dataclass con id, estado (en_curso, completada, error), bitácora y tiempos."],
        [C("GestorTareas"), "Inicia una tarea a la vez en un hilo daemon (una actividad, «todo» o la carga de "
                            "usuarios) y conserva las últimas 12."],
    ], [0.32, 0.68])
    h += seccion("10.2 Secuencia de una tarea desde la web")
    h.append(diagrama_secuencia(["Navegador (app.js)", "Flask (rutas.py)", "GestorTareas", "Hilo de trabajo"], [
        (0, 1, "POST /api/tareas", False),
        (1, 2, "iniciar(actividad, envios, epocas)", False),
        (2, 3, "Thread(daemon=True).start()", False),
        (2, 1, "Tarea (en_curso)", True),
        (1, 0, "202 · tarea", True),
        (3, 3, "avisar(mensaje) → registro", False),
        (0, 1, "GET /api/tareas/actual  (cada 1 s)", False),
        (1, 0, "estado · segundos · registro[-200:]", True),
        (3, 2, "estado = completada | error", True),
        (0, 0, "recarga la página al completar", False),
    ]))
    Contador.figuras += 1
    h.append(P(f"Figura {Contador.figuras}. Secuencia de una tarea en segundo plano.", "pie"))
    h.append(P(f"El candado de {C('GestorTareas')} garantiza que solo haya una tarea en curso; un segundo intento "
               f"responde 409. La función {C('avisar')} que reciben las actividades sustituye a {C('print')}: en consola "
               "imprime y en la web agrega la línea a la bitácora, así los módulos de modelos no dependen de la interfaz."))
    h.append(nota("Las tareas viven en la memoria del proceso: si se reinicia el servidor, la bitácora se pierde (los "
                  "resultados ya guardados no). Por eso el servidor debe ejecutarse con un solo proceso.", "aviso"))

    # ------------------------------------------------------------------ 11
    h += capitulo(11, "Capa web", "Servidor Flask, API JSON, seguridad y diseño de la interfaz.")
    h += seccion("11.1 Fábrica de la aplicación")
    h.append(P(f"{C('crear_app(rutas, gestor, pruebas)')} crea la aplicación con la configuración de sesión, registra "
               "el blueprint, los filtros de formato (entero, decimal, porcentaje y fecha en español), el procesador de "
               "contexto que genera el token CSRF y la función imagen() que agrega la fecha del archivo a la URL para "
               "evitar la caché, y los encabezados de seguridad de cada respuesta."))
    h += seccion("11.2 Rutas")
    h += tabla(["Método", "Ruta", "Descripción"], [
        ["GET", C("/"), "Panel general: indicadores, flujo y ejecución completa."],
        ["GET", C("/datos") + ", " + C("/random-forest") + ", " + C("/kmeans"), "Páginas de las actividades 1, 2 y 3."],
        ["GET", C("/cnn") + ", " + C("/verificacion") + ", " + C("/documentacion"), "Actividades 4 y 5 y documentación."],
        ["GET", C("/usuarios?q=&tipo=&pagina="), "Indicadores de la carga y consulta paginada en Atlas."],
        ["GET", C("/resultados/<nombre>"), "Gráficas y CSV permitidos (lista blanca); el resto responde 404."],
        ["GET", C("/documentos/<nombre>"), "Manuales en PDF."],
        ["POST", C("/api/tareas"), "Inicia una actividad, «todo» o «usuarios» (202, 400 o 409)."],
        ["GET", C("/api/tareas/actual"), "Estado y bitácora de la tarea actual."],
        ["GET", C("/api/estado"), "Actividades completas."],
        ["POST", C("/api/prediccion"), "Predicción de retraso de un envío."],
        ["POST", C("/api/cnn/prediccion"), "Reconoce de 1 a 10 dígitos dibujados."],
        ["GET", C("/api/cnn/muestras"), "Clasifica 5 imágenes aleatorias de MNIST."],
    ], [0.1, 0.42, 0.48], titulo="Rutas de la aplicación")
    h += seccion("11.3 Contratos de la API")
    h.append(codigo("""
POST /api/prediccion        encabezado X-CSRF-Token
{"distancia_km": 380, "peso_kg": 12, "trafico": 5, "preparacion_horas": 2.5, "paquetes": 4}

200 OK
{"ok": true,
 "rf": {"probabilidad": 0.1251, "prediccion": 0, "etiqueta": "A tiempo",
        "votos": 0.04, "ajustada": 0.5954, "proporcion": 0.9114},
 "teorica": 0.4843,
 "puntuacion": -0.063,
 "cluster": {"numero": 2, "nombre": "Tráfico bajo · Pocos paquetes",
             "retrasos": 84.38, "distancia": 1.74},
 "contribuciones": [{"variable": "distancia_km", "nombre": "Distancia", "aporte": 3.23}, ...],
 "acciones": [],
 "avisos": []}

400 Bad Request
{"ok": false, "mensaje": "«Distancia» debe estar entre 1 y 1500 km."}

403 Forbidden   (sin token CSRF o con uno distinto)
{"ok": false, "mensaje": "La sesión expiró. Recarga la página e inténtalo de nuevo."}""", "Predicción de retraso"))
    h.append(codigo("""
POST /api/tareas
{"actividad": "todo", "envios": 1000000, "epocas": 5}

202 Accepted
{"ok": true, "tarea": {"id": "3f2a…", "estado": "en_curso", "registro": [...], ...}}

409 Conflict
{"ok": false, "mensaje": "Ya se está ejecutando «Ejecutar todo». Espera a que termine."}

POST /api/tareas
{"actividad": "usuarios"}                              "cantidad" opcional: 100 a 200,000

POST /api/cnn/prediccion
{"imagenes": ["data:image/png;base64,…", …]}          una imagen por casilla (1 a 10)

200 OK
{"ok": true, "codigo": "44100",
 "resultados": [{"digito": 4, "confianza": 0.9999, "probabilidades": [...],
                 "vista": "data:image/png;base64,…"},
                …]}                                     null en las casillas vacías""",
                    "Tareas y lector de dígitos"))
    h += seccion("11.4 Seguridad")
    h += tabla(["Medida", "Implementación"], [
        ["Política de seguridad de contenido", f"{C('default-src')} y {C('script-src')} solo 'self'; imágenes 'self' y data:; "
                                                f"{C('frame-ancestors')} 'none'. No hay scripts ni estilos en línea."],
        ["Protección CSRF", f"Token aleatorio de 32 bytes por sesión; los POST deben enviarlo en {C('X-CSRF-Token')} "
                            f"y se compara con {C('hmac.compare_digest')}."],
        ["Cookie de sesión", "HttpOnly y SameSite=Strict; clave secreta aleatoria o tomada de SECRET_KEY."],
        ["Validación de entradas", "Tipos, rangos y enteros de cada variable; envíos de 1,000 a 3,000,000; épocas de 1 a 20; "
                                   "usuarios de 100 a 200,000."],
        ["Credenciales de Atlas", f"En {C('.env')}, fuera del repositorio; la contraseña se codifica con {C('quote_plus')} "
                                  "y nunca aparece en la interfaz ni en la bitácora."],
        ["Búsqueda de usuarios", f"Texto de 80 caracteres como máximo y escapado con {C('re.escape')}; el tipo sale de una lista cerrada."],
        ["Límites de tamaño", "Peticiones de 4 MB como máximo; imágenes de 2 MB y 1 megapíxel; 10 imágenes por petición."],
        ["Archivos", "Solo se sirven nombres de una lista blanca; no hay rutas construidas con texto del usuario."],
        ["Exposición", "Escucha en 127.0.0.1 por omisión, sin modo debug ni recargador."],
        ["Otros encabezados", "X-Content-Type-Options: nosniff, Referrer-Policy: same-origin y Cache-Control: no-store en HTML y JSON."],
    ], [0.3, 0.7], titulo="Medidas de seguridad")
    h += seccion("11.5 Interfaz")
    h.append(P(f"Las plantillas heredan de {C('base.html')} (menú lateral, encabezado, bitácora flotante) y usan "
               f"macros de {C('macros.html')} para indicadores, gráficas, botones de tarea y estados vacíos. "
               f"{C('estilos.css')} define la paleta con variables CSS y tres puntos de quiebre (1240, 980 y 620 px). "
               f"{C('app.js')} (sin librerías) se encarga de:"))
    h.append(vinetas([
        "Lanzar tareas, consultar su estado cada segundo, mostrar la bitácora y recargar al terminar.",
        "Sincronizar barras deslizantes y campos numéricos, cargar ejemplos y recalcular la predicción al cambiar un valor.",
        "Dibujar en los lienzos con eventos de puntero (ratón, dedo o lápiz) y enviar las imágenes a la API.",
        "Dar ancho a las barras desde atributos data-pct, porque la CSP no permite estilos en línea.",
    ]))
    h.append(P("Accesibilidad: navegación con aria-current, regiones aria-live para resultados y bitácora, foco "
               "visible, textos alternativos en las gráficas y respeto a prefers-reduced-motion."))

    # ------------------------------------------------------------------ 12
    h += capitulo(12, "Resultados y rendimiento", f"Ejecución completa con {num(d['total'])} envíos y "
                  f"{red.get('epocas', cfg.EPOCAS_CNN)} épocas en CPU.")
    h += seccion("12.1 Resumen de resultados")
    h += tabla(["Actividad", "Indicador", "Resultado"], [
        ["1 · Datos", "Envíos con retraso", f"{num(d['distribucion']['1'])} ({d['porcentaje_retrasos']:.2f} %)"],
        ["2 · Random Forest", "Exactitud / F1 / AUC", f"{pct(rf['accuracy'])} / {rf['f1']:.4f} / {rf['auc']:.4f}"],
        ["2 · Random Forest", "Precisión / recall", f"{pct(rf['precision'])} / {pct(rf['recall'])}"],
        ["3 · K-Means", "Silueta / inercia", f"{km['silueta']:.3f} / {num(km['inercia'])}"],
        ["4 · CNN", "Exactitud en prueba", pct(red["exactitud"]) if red else "—"],
        ["5 · Verificación", "Comprobaciones correctas", f"{ver['correctas']} de {ver['total']}"],
        ["Usuarios", "Inserción en MongoDB Atlas",
         f"{num(us['lote_total'])} en {us['segundos']:.1f} s ({num(us['docs_por_segundo'])} docs/s)" if us else "—"],
    ], [0.24, 0.34, 0.42], titulo="Resultados principales")
    h += seccion("12.2 Tiempos y recursos")
    medicion = contexto["medicion"]
    h += tabla(["Etapa", "Tiempo", "Observación"], [
        ["Generación de datos", f"{d['segundos_total']:.1f} s", f"Incluye CSV de {d['tamano_csv_mb']:.0f} MB y gráficas."],
        ["Random Forest", f"{rf['segundos_entrenamiento']:.1f} s", "Solo el ajuste, con todos los núcleos."],
        ["K-Means", f"{km['segundos_total']:.1f} s", f"Ajuste {km['segundos_entrenamiento']:.1f} s; el resto es silueta, codo, PCA y CSV."],
        ["Red convolucional", f"{red.get('segundos_entrenamiento', 0) / 60:.1f} min", "5 épocas con 8 hilos de CPU."],
        ["Verificación", f"{ver['segundos']:.1f} s", "Con los datos en caché."],
        ["Inserción de usuarios", f"{us['segundos']:.1f} s" if us else "—", "Tarea aparte; depende de la red y del plan de Atlas."],
        ["<b>Proceso completo</b>", f"<b>{medicion['total']}</b>", f"Memoria máxima {medicion['memoria']}."],
    ], [0.26, 0.27, 0.47], resaltar_ultima=True)
    h += tabla(["Archivo", "Tamaño"], [[C(nombre), tamano] for nombre, tamano in contexto["archivos"]],
               [0.6, 0.4], numericas=(1,), titulo="Archivos generados")

    # ------------------------------------------------------------------ 13
    h += capitulo(13, "Instalación y despliegue", "Preparar el entorno, ejecutar y publicar el sistema.")
    h += seccion("13.1 Requisitos")
    h.append(vinetas(["WSL con Ubuntu 22.04 o superior (o Linux) y Python 3.10 o superior.",
                      "8 GB de RAM para 1,000,000 de envíos; unos 2 GB de disco con PyTorch.",
                      "Internet para instalar bibliotecas y descargar MNIST la primera vez.",
                      "Para el módulo de usuarios: un clúster de MongoDB Atlas (el plan gratuito M0 basta) con tu IP "
                      "autorizada en Network Access."]))
    h += seccion("13.2 Instalación")
    h.append(codigo("""
cd ~/universidad/fundamentos-ia
python3 -m venv examen-u3-logistica/.venv
examen-u3-logistica/.venv/bin/python -m pip install torch torchvision \\
    --index-url https://download.pytorch.org/whl/cpu
examen-u3-logistica/.venv/bin/python -m pip install -r examen-u3-logistica/requirements.txt
cp examen-u3-logistica/.env.example examen-u3-logistica/.env     # y escribe tus datos de Atlas""", "Terminal de WSL"))
    h.append(nota("La versión CPU de PyTorch pesa unos 200 MB, frente a más de 2 GB de la versión con CUDA. Sin PyTorch "
                  "el sistema funciona y omite la Actividad 4.", "consejo"))
    h += seccion("13.3 Ejecución")
    h += tabla(["Comando", "Acción"], [
        [C("bash examen-u3-logistica/ejecutar.sh web"), f"Servidor web en http://127.0.0.1:{cfg.PUERTO}."],
        [C("bash examen-u3-logistica/ejecutar.sh consola [opciones]"), f"{C('main.py')}: --envios, --epocas, --sin-cnn, --solo."],
        [C("bash examen-u3-logistica/ejecutar.sh usuarios [cantidad]"), f"Inserta {num(cfg.TOTAL_USUARIOS)} usuarios en Atlas (o verifica la carga)."],
        [C("bash examen-u3-logistica/ejecutar.sh pruebas"), "Pruebas automáticas con unittest."],
        [C("bash examen-u3-logistica/ejecutar.sh manuales"), "Vuelve a generar estos PDF con las métricas actuales."],
    ], [0.55, 0.45])
    h.append(P(f"{C('ejecutar.sh')} elige el intérprete en este orden: {C('LOGISTICA_PYTHON')}, el entorno "
               f"{C('.venv')} del examen y el del repositorio. Desde WSL, el navegador de Windows llega al servidor por "
               f"{C('localhost')}."))
    h += seccion("13.4 Publicación en una red")
    h.append(vinetas([
        f"Define {C('SECRET_KEY')} para que las sesiones sobrevivan a reinicios y {C('LOGISTICA_HOST=0.0.0.0')} para "
        "aceptar otros equipos.",
        "Usa un servidor WSGI con <b>un solo proceso</b> y varios hilos (por ejemplo waitress), porque el gestor de "
        "tareas vive en memoria.",
        "Coloca un proxy con HTTPS delante si se expone fuera de la red local.",
    ]))

    # ------------------------------------------------------------------ 14
    h += capitulo(14, "Pruebas automáticas", f"{contexto['pruebas_total']} pruebas con unittest; corren sin PyTorch y sin tocar Atlas.")
    h.append(P(f"Las pruebas de modelos y web comparten un proyecto temporal de 5,000 envíos que se entrena una sola vez "
               f"({C('tests/utilidades.py')}), así se ejecutan en menos de 20 segundos sin modificar los datos reales. "
               f"Las de usuarios usan {C('mongomock')}, una base MongoDB en memoria; si no está instalado, se omiten."))
    descripciones = {
        "test_generacion": "Reproduce el Bloque 2 del original instrucción por instrucción y compara; rangos, tipos, "
                           "semillas, sigmoide y límites.",
        "test_modelos": "Archivos generados, métricas del RF, predicción, K-Means, nombres de clusters, verificación y "
                        "detección de datos corruptos.",
        "test_cnn": "Preprocesamiento (vacío, centrado, fondo oscuro), imágenes inválidas y arquitectura de 421,642 parámetros.",
        "test_web": "Páginas, encabezados de seguridad, lista blanca de archivos, CSRF, validación, predicción y tareas.",
        "test_usuarios": "Generación determinista, bloques, reanudación, límite de espacio, búsqueda, paginación y página web.",
    }
    h += tabla(["Archivo", "Pruebas", "Qué verifica"],
               [[C(f"tests/{modulo}.py"), str(n), descripciones.get(modulo, "")] for modulo, n in contexto["pruebas"].items()],
               [0.3, 0.13, 0.57], numericas=(1,), titulo="Cobertura de las pruebas")
    h.append(codigo(f"""
$ bash examen-u3-logistica/ejecutar.sh pruebas
test_prediccion_de_envio_critico_sugiere_acciones (tests.test_web.PruebasWeb...) ... ok
...
Ran {contexto['pruebas_total']} tests
OK""", "Resultado esperado"))
    h.append(P(f"Además, {C('docs/capturar_pantallas.mjs')} recorre la interfaz con Chrome sin ventana (protocolo DevTools, "
               "sin dependencias de npm): genera predicciones, dibuja el código 44100 con eventos reales del ratón, lanza "
               "una verificación y guarda las capturas del manual de usuario."))

    # ------------------------------------------------------------------ 15
    h += capitulo(15, "Mantenimiento y mejoras", "Cómo modificar el sistema y qué limitaciones conocer.")
    h += seccion("15.1 Tareas frecuentes")
    h += tabla(["Quiero…", "Dónde"], [
        ["Cambiar hiperparámetros", f"{C('configuracion.py')}: PARAMETROS_RF, N_CLUSTERS, EPOCAS_CNN…"],
        ["Cambiar la regla de generación", f"{C('INTERCEPTO')}, {C('COEFICIENTES')} y {C('RANGOS')}; los datos dejarán de "
                                           "coincidir con el original."],
        ["Agregar una comprobación", f"Una llamada a {C('_comprobar')} en {C('verificacion.py')}."],
        ["Agregar una actividad", f"Módulo con entrenar(), entrada en {C('ACTIVIDADES')}, rama en "
                                  f"{C('ejecutar_actividad')}, plantilla y ruta en {C('web/rutas.py')}."],
        ["Cambiar la carga de usuarios", f"{C('TOTAL_USUARIOS')}, {C('BLOQUE_USUARIOS')} y {C('LOTE_USUARIOS')} en "
                                         f"{C('configuracion.py')}."],
        ["Borrar los usuarios cargados", f"En Atlas: {C('db.usuarios.deleteMany({lote: \'carga_masiva_logistica\'})')}."],
        ["Actualizar manuales", f"{C('node docs/capturar_pantallas.mjs')} con la web activa y luego "
                                f"{C('ejecutar.sh manuales')}."],
    ], [0.3, 0.7])
    h += seccion("15.2 Limitaciones")
    h.append(vinetas([
        "Los datos son sintéticos con variables independientes: los modelos aprenden la regla de simulación, no "
        "patrones reales de la empresa.",
        f"El Random Forest ocupa {rf['tamano_modelo_mb']:.0f} MB y tarda unos segundos en cargarse la primera vez.",
        "Las probabilidades del bosque están calibradas para clases equilibradas; la web muestra la versión ajustada.",
        "MNIST contiene dígitos limpios y centrados; guías reales requerirían segmentar los dígitos y reentrenar con "
        "ejemplos de la empresa.",
        "Las tareas en segundo plano no persisten si se reinicia el servidor.",
        f"El plan gratuito de Atlas escribe a unos {num(us['docs_por_segundo']) if us else '900'} documentos por segundo "
        "y admite 512 MB en total; la búsqueda de texto libre recorre toda la colección.",
    ]))
    h += seccion("15.3 Mejoras propuestas")
    h.append(vinetas([
        "Calibrar las probabilidades (CalibratedClassifierCV) y ajustar el umbral según el costo de un retraso.",
        "Probar Gradient Boosting o HistGradientBoosting, más ligeros que el bosque actual.",
        "Usar MiniBatchKMeans y elegir k con criterios de negocio además del codo.",
        "Aumentar datos para la CNN (rotaciones y grosores) y leer la guía completa con segmentación automática.",
        "Guardar el historial de predicciones en MongoDB, junto a los usuarios, para monitorear el modelo.",
        "Usar Atlas Search (índice de texto) para buscar usuarios entre millones de documentos.",
    ]))
    return h
