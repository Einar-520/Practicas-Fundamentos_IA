# Examen Unidad 3 · Sistema Inteligente de Distribución

**Logística Mexicana S.A. de C.V.** · Fundamentos de Inteligencia Artificial

El programa del examen (`original/p28examenunidad3.py`) modificado y **dividido en
módulos independientes**, con una **interfaz web en Flask** y sus manuales técnico y
de usuario en PDF ([docs/](docs/)).

| Actividad | Módulo | Qué hace |
|---|---|---|
| 1 · Datos | `logistica/generacion_datos.py` | Genera 1,000,000 de envíos con la regla sigmoide del original (semilla 42). |
| 2 · Random Forest | `logistica/bosque_aleatorio.py` | Predice si un envío llegará con retraso. |
| 3 · K-Means | `logistica/agrupamiento.py` | Agrupa los envíos en 3 segmentos sin usar la columna `retraso`. |
| 4 · CNN | `logistica/red_convolucional.py` | Reconoce dígitos escritos a mano (MNIST) para leer códigos postales. |
| 5 · Verificación | `logistica/verificacion.py` | Los 4 `assert` del original y 12 comprobaciones más. |

Módulos de apoyo: `configuracion.py` (Bloque 1: constantes y rutas), `pipeline.py`
(orquestación y tareas en segundo plano), `almacen.py` (`resultados/metricas.json`) y
`graficas.py` (matplotlib y seaborn). La capa web está en `web/`.

## Resultados con 1,000,000 de envíos

| Métrica | Valor |
|---|---|
| Envíos con retraso | 911,403 (91.14 %) |
| Random Forest · exactitud / F1 / AUC | 91.07 % · 0.9491 · 0.9638 |
| K-Means · silueta | 0.138 (3 clusters: tráfico alto, muchos paquetes, tráfico bajo) |
| CNN · exactitud en prueba (5 épocas) | 99.09 % |
| Verificación | 16 de 16 correctas |
| Tiempo total / memoria máxima | 7 min 52 s · 2.6 GB (CPU de 16 procesadores lógicos, sin GPU) |

## Instalación

Desde la raíz del repositorio, en WSL:

```bash
python3 -m venv examen-u3-logistica/.venv
examen-u3-logistica/.venv/bin/python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
examen-u3-logistica/.venv/bin/python -m pip install -r examen-u3-logistica/requirements.txt
```

Sin PyTorch todo funciona salvo la Actividad 4. Para usar otro intérprete, define
`LOGISTICA_PYTHON=/ruta/a/python`.

## Uso

```bash
bash examen-u3-logistica/ejecutar.sh web        # http://127.0.0.1:5310
bash examen-u3-logistica/ejecutar.sh consola    # las 5 actividades, como el original
bash examen-u3-logistica/ejecutar.sh consola --envios 50000 --epocas 1   # prueba rápida
bash examen-u3-logistica/ejecutar.sh consola --solo kmeans               # una actividad
bash examen-u3-logistica/ejecutar.sh pruebas    # 30 pruebas automáticas
bash examen-u3-logistica/ejecutar.sh manuales   # docs/Manual_Tecnico.pdf y Manual_Usuario.pdf
```

En la web, **Ejecutar todo** (panel general) corre las cinco actividades en segundo
plano y muestra la bitácora. Después se puede:

- capturar un envío y obtener su probabilidad de retraso, su segmento y acciones sugeridas;
- dibujar un código postal de 5 dígitos para que la CNN lo lea;
- revisar métricas, gráficas y las 16 validaciones.

Variables de entorno: `LOGISTICA_ENVIOS`, `LOGISTICA_EPOCAS`, `LOGISTICA_CNN=0`,
`LOGISTICA_PUERTO`, `LOGISTICA_HOST`, `LOGISTICA_BASE` y `LOGISTICA_MNIST`.

## Estructura

```text
examen-u3-logistica/
├── main.py, app.py, ejecutar.sh
├── logistica/          configuracion, generacion_datos, bosque_aleatorio, agrupamiento,
│                       red_convolucional, verificacion, pipeline, almacen, graficas
├── web/                rutas.py, templates/, static/
├── tests/              unittest (generación, modelos, CNN y web)
├── docs/               manuales en PDF, capturas y generar_manuales.py
├── original/           p28examenunidad3.py tal como lo entregó el profesor
├── datos/              envios_logistica.csv y MNIST            (no se versiona)
├── modelos/            random_forest.joblib, kmeans, escalador, cnn_logistica.pth (no se versiona)
└── resultados/         metricas.json, gráficas PNG y CSV de perfiles
```
