"""Actividades 2, 3 y 5: Random Forest, K-Means y verificación con 5,000 envíos."""
import unittest

import numpy as np
import pandas as pd

from logistica import agrupamiento, almacen, bosque_aleatorio, pipeline, verificacion
from logistica import configuracion as cfg

from .utilidades import ENVIOS_PRUEBA, proyecto_entrenado


class PruebasModelos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rutas, cls.resultado = proyecto_entrenado()
        cls.metricas = almacen.leer_metricas(cls.rutas)

    def test_archivos_generados(self):
        for ruta in (self.rutas.csv_envios, self.rutas.csv_segmentados, self.rutas.modelo_rf,
                     self.rutas.modelo_kmeans, self.rutas.escalador, self.rutas.metricas):
            self.assertTrue(ruta.exists(), ruta.name)
        for nombre in ("distribucion_retrasos.png", "matriz_confusion.png", "curva_roc.png",
                       "importancia_variables.png", "segmentacion_kmeans.png", "segmentacion_separacion.png",
                       "segmentacion_pca.png", "metodo_codo.png"):
            self.assertTrue((self.rutas.resultados / nombre).exists(), nombre)

    def test_metricas_del_random_forest(self):
        rf = self.metricas["random_forest"]
        self.assertEqual(rf["entrenamiento"] + rf["prueba"], ENVIOS_PRUEBA)
        self.assertEqual(rf["prueba"], int(ENVIOS_PRUEBA * cfg.PROPORCION_PRUEBA))
        for clave in ("accuracy", "precision", "recall", "f1", "auc"):
            self.assertTrue(0 <= rf[clave] <= 1, clave)
        self.assertGreater(rf["auc"], 0.85)
        self.assertEqual(np.array(rf["matriz_confusion"]).sum(), rf["prueba"])
        self.assertAlmostEqual(sum(f["importancia"] for f in rf["importancias"]), 1.0, places=6)
        self.assertEqual(rf["importancias"][0]["variable"], "distancia_km")   # el mayor coeficiente

    def test_prediccion_individual(self):
        envios = pd.DataFrame([
            {"distancia_km": 20, "peso_kg": 2, "trafico": 1, "preparacion_horas": 0.5, "paquetes": 1},
            {"distancia_km": 1450, "peso_kg": 38, "trafico": 10, "preparacion_horas": 11, "paquetes": 20},
        ])
        salida = bosque_aleatorio.predecir(envios, self.rutas)
        self.assertEqual(list(salida["prediccion"]), [0, 1])
        self.assertTrue(salida["probabilidad_retraso"].between(0, 1).all())
        self.assertTrue(salida["votos_retraso"].between(0, 1).all())

    def test_kmeans(self):
        km = self.metricas["kmeans"]
        self.assertEqual(km["n_clusters"], cfg.N_CLUSTERS)
        self.assertEqual(sum(km["cantidad"].values()), ENVIOS_PRUEBA)
        self.assertEqual(len(km["nombres"]), cfg.N_CLUSTERS)
        self.assertEqual(len(km["codo"]["inercia"]), len(cfg.K_CODO))
        self.assertTrue(all(a >= b for a, b in zip(km["codo"]["inercia"], km["codo"]["inercia"][1:])))
        self.assertEqual(len(km["variables_separacion"]), 2)
        segmentados = almacen.leer_csv(self.rutas.csv_segmentados)
        self.assertEqual(sorted(segmentados["cluster"].unique()), list(range(cfg.N_CLUSTERS)))
        asignados = agrupamiento.asignar(segmentados.head(50), self.rutas)
        self.assertTrue((asignados["cluster"].to_numpy() == segmentados.head(50)["cluster"].to_numpy()).all())

    def test_nombres_de_clusters(self):
        centros = np.array([[1.2, 0, 0, 0.6, 0], [0, 0, -0.9, 0, 0], [0.1, 0.1, 0, 0, 0.1]])
        self.assertEqual(agrupamiento.nombrar_clusters(centros),
                         ["Larga distancia · Preparación larga", "Tráfico bajo", "Perfil promedio"])

    def test_verificacion(self):
        self.assertTrue(self.resultado["todas_correctas"],
                        [c for c in self.resultado["comprobaciones"] if not c["ok"]])
        originales = [c for c in self.resultado["comprobaciones"] if c["original"]]
        self.assertEqual(len(originales), 4)
        verificacion.afirmar(self.resultado)

    def test_verificacion_detecta_errores(self):
        datos = almacen.leer_csv(self.rutas.csv_segmentados).copy()
        datos.loc[0, "retraso"] = 2
        datos.loc[1, "peso_kg"] = np.nan
        resultado = verificacion.verificar(datos, self.rutas, lambda _m: None, incluir_cnn=False)
        fallidas = {c["clave"] for c in resultado["comprobaciones"] if not c["ok"]}
        self.assertTrue({"binaria", "nulos"} <= fallidas)
        with self.assertRaises(AssertionError):
            verificacion.afirmar(resultado)
        verificacion.verificar(None, self.rutas, lambda _m: None, incluir_cnn=False)   # restaura el resultado

    def test_estado_del_pipeline(self):
        estado = pipeline.estado(self.rutas)
        self.assertEqual([info["numero"] for info in estado.values()], [1, 2, 3, 4, 5])
        for clave in ("datos", "random_forest", "kmeans", "verificacion"):
            self.assertTrue(estado[clave]["completa"], clave)
        entorno = self.metricas["entorno"]   # lo registra ejecutar_todo al terminar
        self.assertEqual(entorno["envios"], ENVIOS_PRUEBA)
        self.assertGreater(entorno["segundos_total"], 0)
        self.assertTrue(entorno["versiones"]["python"])


if __name__ == "__main__":
    unittest.main()
