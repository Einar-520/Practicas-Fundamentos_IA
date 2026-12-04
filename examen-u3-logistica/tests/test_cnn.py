"""Actividad 4: red convolucional y preprocesamiento de dígitos dibujados."""
import base64
import io
import unittest

import numpy as np

from logistica import red_convolucional as rc

TORCH = rc.torch_disponible()


def lienzo_png(dibujar=None, fondo="white") -> str:
    from PIL import Image, ImageDraw

    imagen = Image.new("RGB", (140, 140), fondo)
    if dibujar:
        dibujar(ImageDraw.Draw(imagen))
    buffer = io.BytesIO()
    imagen.save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


class PruebasPreprocesamiento(unittest.TestCase):
    def test_lienzo_vacio(self):
        self.assertIsNone(rc.preprocesar(rc.decodificar_imagen(lienzo_png())))

    def test_trazo_centrado_como_mnist(self):
        uno = lienzo_png(lambda d: d.line([(20, 10), (20, 70)], fill="black", width=10))   # arriba a la izquierda
        imagen = rc.preprocesar(rc.decodificar_imagen(uno))
        self.assertEqual(imagen.shape, (28, 28))
        self.assertAlmostEqual(float(imagen.max()), 1.0, places=2)
        filas, columnas = np.nonzero(imagen > 0.1)
        self.assertLessEqual(filas.max() - filas.min() + 1, 21)        # cabe en 20×20
        yy, xx = np.indices(imagen.shape)
        self.assertAlmostEqual((yy * imagen).sum() / imagen.sum(), 13.5, delta=1.0)   # centro de masa
        self.assertAlmostEqual((xx * imagen).sum() / imagen.sum(), 13.5, delta=1.0)

    def test_fondo_oscuro_no_se_invierte(self):
        claro = rc.preprocesar(rc.decodificar_imagen(lienzo_png(lambda d: d.line([(70, 20), (70, 120)], fill="black", width=12))))
        oscuro = rc.preprocesar(rc.decodificar_imagen(lienzo_png(lambda d: d.line([(70, 20), (70, 120)], fill="white", width=12), fondo="black")))
        np.testing.assert_allclose(claro, oscuro, atol=0.02)

    def test_imagen_invalida(self):
        with self.assertRaises(Exception):
            rc.decodificar_imagen("data:image/png;base64,xxxx")

    def test_png_base64(self):
        texto = rc.imagen_a_png_base64(np.zeros((28, 28)), escala=2)
        self.assertTrue(texto.startswith("data:image/png;base64,"))


@unittest.skipUnless(TORCH, "PyTorch no está instalado")
class PruebasRed(unittest.TestCase):
    def test_arquitectura_del_original(self):
        import torch

        red = rc._crear_red()
        self.assertEqual(rc.contar_parametros(red), 421_642)
        self.assertEqual(tuple(red(torch.zeros(2, 1, 28, 28)).shape), (2, 10))


if __name__ == "__main__":
    unittest.main()
