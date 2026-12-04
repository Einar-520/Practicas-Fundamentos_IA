"""Actividad 1: la generación reproduce al programa original."""
import unittest

import numpy as np

from logistica import configuracion as cfg
from logistica.generacion_datos import generar, probabilidad_teorica, puntuacion_riesgo, resumen, sigmoide


def generar_como_el_original(total: int) -> dict:
    """Mismas instrucciones que el Bloque 2 de p28examenunidad3.py."""
    np.random.seed(42)
    distancia_km = np.random.uniform(1, 1500, total)
    peso_kg = np.random.uniform(0.1, 40, total)
    trafico = np.random.randint(1, 11, total)
    preparacion_horas = np.random.uniform(0.1, 12, total)
    paquetes = np.random.randint(1, 21, total)
    puntuacion = (-3.8 + 0.85 * (distancia_km / 100) + 0.32 * (trafico - 5) + 0.55 * (preparacion_horas - 2)
                  + 0.08 * ((peso_kg - 20) / 5) + 0.18 * (paquetes - 2))
    probabilidad = 1 / (1 + np.exp(-puntuacion))
    retraso = (np.random.rand(total) < probabilidad).astype(int)
    return {"distancia_km": distancia_km, "peso_kg": peso_kg, "trafico": trafico,
            "preparacion_horas": preparacion_horas, "paquetes": paquetes, "retraso": retraso}


class PruebasGeneracion(unittest.TestCase):
    def test_reproduce_los_datos_del_original(self):
        datos = generar(5_000)
        original = generar_como_el_original(5_000)
        for columna, valores in original.items():
            np.testing.assert_allclose(datos[columna].to_numpy(), valores, err_msg=columna)

    def test_columnas_tipos_y_rangos(self):
        datos = generar(3_000)
        self.assertEqual(list(datos.columns), cfg.VARIABLES + [cfg.OBJETIVO])
        for variable, (minimo, maximo, entero) in cfg.RANGOS.items():
            self.assertGreaterEqual(datos[variable].min(), minimo, variable)
            self.assertLessEqual(datos[variable].max(), maximo, variable)
            self.assertEqual(np.issubdtype(datos[variable].dtype, np.integer), entero, variable)
        self.assertTrue(datos[cfg.OBJETIVO].isin([0, 1]).all())
        self.assertEqual(int(datos.isnull().sum().sum()), 0)

    def test_misma_semilla_mismos_datos_y_otra_semilla_distintos(self):
        self.assertTrue(generar(2_000, 42).equals(generar(2_000, 42)))
        self.assertFalse(generar(2_000, 42).equals(generar(2_000, 7)))

    def test_puntuacion_y_sigmoide(self):
        envio = {"distancia_km": 100.0, "peso_kg": 20.0, "trafico": 5, "preparacion_horas": 2.0, "paquetes": 2}
        # Todas las variables en su centro salvo la distancia: -3.8 + 0.85 = -2.95
        self.assertAlmostEqual(float(puntuacion_riesgo(envio)), -2.95)
        self.assertAlmostEqual(float(probabilidad_teorica(envio)), 1 / (1 + np.exp(2.95)))
        self.assertAlmostEqual(float(sigmoide(0)), 0.5)

    def test_limites_del_total(self):
        with self.assertRaises(ValueError):
            generar(cfg.MINIMO_ENVIOS - 1)
        with self.assertRaises(ValueError):
            generar(cfg.MAXIMO_ENVIOS + 1)

    def test_resumen(self):
        datos = generar(4_000)
        info = resumen(datos)
        self.assertEqual(info["total"], 4_000)
        self.assertEqual(sum(info["distribucion"].values()), 4_000)
        self.assertEqual(len(info["primeros"]), 10)
        self.assertAlmostEqual(info["porcentaje_retrasos"], datos[cfg.OBJETIVO].mean() * 100)


if __name__ == "__main__":
    unittest.main()
