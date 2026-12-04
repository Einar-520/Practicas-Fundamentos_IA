"""Actividad 4: aprendizaje profundo con una CNN (Bloque 5 del original).

La red del profesor (2 convoluciones + 2 max-pooling + 2 capas densas) aprende
a reconocer dígitos escritos a mano con MNIST. En el contexto logístico se usa
para leer códigos postales manuscritos en las guías de envío: la interfaz web
permite dibujar los 5 dígitos y la red los reconoce.

PyTorch se importa solo al usar este módulo, así el resto del sistema funciona
aunque el intérprete no lo tenga instalado.
"""
from __future__ import annotations

import base64
import importlib.util
import io
import time

import numpy as np

from . import almacen, graficas
from .configuracion import (DESVIACION_MNIST, EPOCAS_CNN, LOTE_ENTRENAMIENTO, LOTE_PRUEBA,
                            MEDIA_MNIST, RUTAS, SEMILLA, TASA_APRENDIZAJE, Rutas, avisar_consola)

_MODELO = {"clave": None, "red": None}


def torch_disponible() -> bool:
    """Comprueba que PyTorch esté instalado sin importarlo (importarlo tarda varios segundos)."""
    return all(importlib.util.find_spec(m) is not None for m in ("torch", "torchvision"))


def _crear_red():
    import torch.nn as nn

    class RedCNN(nn.Module):
        """Arquitectura original: 28×28 → conv 32 → pool 14×14 → conv 64 → pool 7×7 → 128 → 10."""

        def __init__(self):
            super().__init__()
            self.conv1 = nn.Conv2d(1, 32, 3, padding=1)
            self.conv2 = nn.Conv2d(32, 64, 3, padding=1)
            self.pool = nn.MaxPool2d(2)
            self.relu = nn.ReLU()
            self.fc1 = nn.Linear(64 * 7 * 7, 128)
            self.fc2 = nn.Linear(128, 10)

        def forward(self, x):
            x = self.pool(self.relu(self.conv1(x)))
            x = self.pool(self.relu(self.conv2(x)))
            x = x.view(x.size(0), -1)
            x = self.relu(self.fc1(x))
            return self.fc2(x)

    return RedCNN()


def contar_parametros(red) -> int:
    return int(sum(p.numel() for p in red.parameters()))


def _conjuntos(rutas: Rutas, descargar: bool = True):
    from torchvision import datasets, transforms

    transformacion = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize((MEDIA_MNIST,), (DESVIACION_MNIST,)),
    ])
    entrenamiento = datasets.MNIST(str(rutas.mnist), train=True, download=descargar, transform=transformacion)
    prueba = datasets.MNIST(str(rutas.mnist), train=False, download=descargar, transform=transformacion)
    return entrenamiento, prueba


def entrenar(rutas: Rutas = RUTAS, avisar=avisar_consola, epocas: int = EPOCAS_CNN,
             limite_entrenamiento: int | None = None) -> dict:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    from torch.utils.data import DataLoader, Subset

    avisar("ACTIVIDAD 4: CNN")
    torch.manual_seed(SEMILLA)
    dispositivo = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    avisar(f"Dispositivo: {dispositivo}" + (f" ({torch.cuda.get_device_name(0)})" if dispositivo.type == "cuda" else
                                             f" · {torch.get_num_threads()} hilos"))
    entrenamiento, prueba = _conjuntos(rutas)
    if limite_entrenamiento:
        entrenamiento = Subset(entrenamiento, range(min(limite_entrenamiento, len(entrenamiento))))
    cargador_entrenamiento = DataLoader(entrenamiento, batch_size=LOTE_ENTRENAMIENTO, shuffle=True)
    cargador_prueba = DataLoader(prueba, batch_size=LOTE_PRUEBA, shuffle=False)
    avisar(f"MNIST: {len(entrenamiento):,} imágenes de entrenamiento y {len(prueba):,} de prueba.")

    red = _crear_red().to(dispositivo)
    perdida = nn.CrossEntropyLoss()
    optimizador = optim.Adam(red.parameters(), lr=TASA_APRENDIZAJE)
    perdidas, exactitudes = [], []
    inicio = time.perf_counter()
    for epoca in range(epocas):
        red.train()
        perdida_total, correctos, vistos = 0.0, 0, 0
        for imagenes, etiquetas in cargador_entrenamiento:
            imagenes, etiquetas = imagenes.to(dispositivo), etiquetas.to(dispositivo)
            optimizador.zero_grad()
            salidas = red(imagenes)
            error = perdida(salidas, etiquetas)
            error.backward()
            optimizador.step()
            perdida_total += error.item()
            correctos += (salidas.argmax(dim=1) == etiquetas).sum().item()
            vistos += etiquetas.size(0)
        perdidas.append(perdida_total / len(cargador_entrenamiento))
        exactitudes.append(correctos / vistos)
        avisar(f"Época {epoca + 1}/{epocas}: pérdida {perdidas[-1]:.4f} · exactitud {exactitudes[-1]:.2%}")
    segundos = time.perf_counter() - inicio

    red.eval()
    reales, predichos = [], []
    with torch.no_grad():
        for imagenes, etiquetas in cargador_prueba:
            salidas = red(imagenes.to(dispositivo))
            predichos.append(salidas.argmax(dim=1).cpu().numpy())
            reales.append(etiquetas.numpy())
    reales, predichos = np.concatenate(reales), np.concatenate(predichos)
    exactitud = float((reales == predichos).mean())
    matriz = np.zeros((10, 10), dtype=int)
    np.add.at(matriz, (reales, predichos), 1)
    por_digito = (np.diag(matriz) / matriz.sum(axis=1)).tolist()
    avisar(f"ACCURACY CNN: {exactitud * 100:.2f} %")

    # Predicción individual del original (primera imagen de prueba) y una muestra.
    imagen, etiqueta_real = prueba[0]
    with torch.no_grad():
        prediccion = int(red(imagen.unsqueeze(0).to(dispositivo)).argmax(dim=1).item())
    avisar(f"Predicción individual: real {etiqueta_real}, reconocido {prediccion}")
    desnormalizar = (lambda t: t.squeeze().numpy() * DESVIACION_MNIST + MEDIA_MNIST)
    graficas.prediccion_individual(desnormalizar(imagen), etiqueta_real, prediccion,
                                   rutas.resultados / "prediccion_cnn.png")
    indices = np.random.RandomState(SEMILLA).choice(len(prueba), 32, replace=False)
    graficas.muestras_cnn([desnormalizar(prueba[i][0]) for i in indices], reales[indices], predichos[indices],
                          rutas.resultados / "muestras_cnn.png")
    graficas.entrenamiento_cnn(perdidas, exactitudes, rutas.resultados / "entrenamiento_cnn.png")
    graficas.matriz_confusion(matriz, [str(d) for d in range(10)], "Matriz de confusión · CNN",
                              rutas.resultados / "matriz_confusion_cnn.png", tamano=(6.2, 5.2))

    torch.save(red.state_dict(), rutas.modelo_cnn)
    errores = np.flatnonzero(reales != predichos)
    resultado = {
        "exactitud": exactitud, "perdidas": perdidas, "exactitud_entrenamiento": exactitudes,
        "epocas": epocas, "matriz_confusion": matriz, "exactitud_por_digito": por_digito,
        "errores": int(errores.size), "prueba": int(len(prueba)),
        "entrenamiento": int(len(entrenamiento)), "parametros": contar_parametros(red),
        "dispositivo": str(dispositivo), "segundos_entrenamiento": segundos,
        "prediccion_individual": {"real": int(etiqueta_real), "predicho": prediccion},
        "confusiones_frecuentes": _confusiones(matriz),
    }
    almacen.guardar_seccion("cnn", resultado, rutas)
    avisar(f"CNN lista en {segundos:.1f} s · {resultado['parametros']:,} parámetros.")
    return resultado


def _confusiones(matriz: np.ndarray, cuantas: int = 5) -> list[dict]:
    fuera = matriz.copy()
    np.fill_diagonal(fuera, 0)
    planas = np.argsort(-fuera, axis=None)[:cuantas]
    return [{"real": int(i // 10), "predicho": int(i % 10), "veces": int(fuera.flat[i])}
            for i in planas if fuera.flat[i] > 0]


def cargar_red(rutas: Rutas = RUTAS):
    import torch

    if not rutas.modelo_cnn.exists():
        raise FileNotFoundError("Primero entrena la CNN (Actividad 4).")
    clave = rutas.modelo_cnn.stat().st_mtime
    if _MODELO["clave"] != clave:
        red = _crear_red()
        red.load_state_dict(torch.load(rutas.modelo_cnn, map_location="cpu", weights_only=True))
        red.eval()
        _MODELO.update(clave=clave, red=red)
    return _MODELO["red"]


# ---------------------------------------------------------------------------
# Imágenes dibujadas en la interfaz web
# ---------------------------------------------------------------------------
def decodificar_imagen(texto_base64: str):
    """Recibe «data:image/png;base64,...» y devuelve una imagen PIL en escala de grises."""
    from PIL import Image

    if "," in texto_base64:
        texto_base64 = texto_base64.split(",", 1)[1]
    crudo = base64.b64decode(texto_base64, validate=True)
    if len(crudo) > 2_000_000:
        raise ValueError("La imagen es demasiado grande.")
    imagen = Image.open(io.BytesIO(crudo))
    if imagen.width * imagen.height > 1_000_000:
        raise ValueError("La imagen es demasiado grande.")
    fondo = Image.new("RGBA", imagen.size, (0, 0, 0, 255))
    return Image.alpha_composite(fondo, imagen.convert("RGBA")).convert("L")


def preprocesar(imagen) -> np.ndarray | None:
    """Imita el preprocesamiento de MNIST: trazo blanco sobre fondo negro, el dígito
    cabe en 20×20 y su centro de masa queda en el centro de un lienzo de 28×28."""
    from PIL import Image

    arreglo = np.asarray(imagen, dtype=np.float32)
    if arreglo.mean() > 127:                       # fondo claro: invertir
        arreglo = 255 - arreglo
    arreglo[arreglo < 30] = 0
    filas, columnas = np.nonzero(arreglo)
    if filas.size < 10:
        return None                                # lienzo vacío
    recorte = arreglo[filas.min():filas.max() + 1, columnas.min():columnas.max() + 1]
    alto, ancho = recorte.shape
    escala = 20.0 / max(alto, ancho)
    nuevo = (max(1, round(ancho * escala)), max(1, round(alto * escala)))
    pequeno = np.asarray(Image.fromarray(recorte.astype(np.uint8)).resize(nuevo, Image.LANCZOS), dtype=np.float32)
    lienzo = np.zeros((28, 28), dtype=np.float32)
    y0, x0 = (28 - pequeno.shape[0]) // 2, (28 - pequeno.shape[1]) // 2
    lienzo[y0:y0 + pequeno.shape[0], x0:x0 + pequeno.shape[1]] = pequeno
    total = lienzo.sum()
    if total > 0:
        yy, xx = np.indices(lienzo.shape)
        dy = int(round(13.5 - (yy * lienzo).sum() / total))
        dx = int(round(13.5 - (xx * lienzo).sum() / total))
        lienzo = np.roll(np.roll(lienzo, dy, axis=0), dx, axis=1)
    return lienzo / 255.0


def predecir_imagenes(imagenes_28: list[np.ndarray], rutas: Rutas = RUTAS) -> list[dict]:
    import torch

    red = cargar_red(rutas)
    lote = torch.tensor(np.stack(imagenes_28)[:, None, :, :], dtype=torch.float32)
    lote = (lote - MEDIA_MNIST) / DESVIACION_MNIST
    with torch.no_grad():
        probabilidades = torch.softmax(red(lote), dim=1).numpy()
    return [{"digito": int(p.argmax()), "confianza": float(p.max()), "probabilidades": p.round(4).tolist()}
            for p in probabilidades]


def muestras_prueba(cantidad: int = 5, semilla: int | None = None, rutas: Rutas = RUTAS):
    """Imágenes reales de MNIST (prueba) sin normalizar, para la demostración web."""
    from torchvision import datasets

    prueba = datasets.MNIST(str(rutas.mnist), train=False, download=False)
    rng = np.random.default_rng(semilla)
    indices = rng.choice(len(prueba), cantidad, replace=False)
    imagenes = [np.asarray(prueba[int(i)][0], dtype=np.float32) / 255.0 for i in indices]
    reales = [int(prueba[int(i)][1]) for i in indices]
    return imagenes, reales


def imagen_a_png_base64(imagen_28: np.ndarray, escala: int = 4) -> str:
    from PIL import Image

    pixeles = (np.clip(imagen_28, 0, 1) * 255).astype(np.uint8)
    grande = Image.fromarray(pixeles).resize((28 * escala, 28 * escala), Image.NEAREST)
    buffer = io.BytesIO()
    grande.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()
