"""Interfaz web: páginas, seguridad y API JSON."""
import re
import time
import unittest

from logistica.pipeline import GestorTareas, Tarea
from web import crear_app
from web.rutas import ajustar_a_proporcion, contribuciones, validar_envio

from .utilidades import proyecto_entrenado

ENVIO = {"distancia_km": 380, "peso_kg": 12, "trafico": 5, "preparacion_horas": 2.5, "paquetes": 4}


class PruebasWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rutas, _ = proyecto_entrenado()
        cls.app = crear_app(cls.rutas, pruebas=True)

    def setUp(self):
        self.cliente = self.app.test_client()
        html = self.cliente.get("/").get_data(as_text=True)
        self.token = re.search(r'name="csrf-token" content="(\w+)"', html).group(1)

    def post(self, url, datos, token=True):
        encabezados = {"X-CSRF-Token": self.token} if token else {}
        return self.cliente.post(url, json=datos, headers=encabezados)

    def test_paginas(self):
        for url, texto in [("/", "Flujo del sistema"), ("/datos", "Regla de generación"),
                           ("/random-forest", "Predecir el retraso"), ("/kmeans", "Perfil promedio"),
                           ("/cnn", "Lector de código postal"), ("/verificacion", "Original del examen"),
                           ("/documentacion", "Arquitectura en capas")]:
            respuesta = self.cliente.get(url)
            self.assertEqual(respuesta.status_code, 200, url)
            self.assertIn(texto, respuesta.get_data(as_text=True), url)

    def test_encabezados_de_seguridad(self):
        respuesta = self.cliente.get("/")
        self.assertIn("default-src 'self'", respuesta.headers["Content-Security-Policy"])
        self.assertIn("frame-ancestors 'none'", respuesta.headers["Content-Security-Policy"])
        self.assertEqual(respuesta.headers["X-Content-Type-Options"], "nosniff")

    def test_archivos_permitidos(self):
        for url, codigo in [("/resultados/curva_roc.png", 200), ("/resultados/metricas.json", 200),
                            ("/resultados/envios_segmentados.csv", 404),
                            ("/resultados/..%2Fmodelos%2Frandom_forest.joblib", 404),
                            ("/documentos/app.py", 404), ("/no-existe", 404)]:
            with self.cliente.get(url) as respuesta:
                self.assertEqual(respuesta.status_code, codigo, url)

    def test_csrf_obligatorio(self):
        self.assertEqual(self.post("/api/prediccion", ENVIO, token=False).status_code, 403)
        self.assertEqual(self.post("/api/tareas", {"actividad": "datos"}, token=False).status_code, 403)

    def test_prediccion(self):
        respuesta = self.post("/api/prediccion", ENVIO)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(0 <= datos["rf"]["probabilidad"] <= 1)
        self.assertIn(datos["rf"]["etiqueta"], ("A tiempo", "Retrasado"))
        self.assertIn(datos["cluster"]["numero"], (0, 1, 2))
        self.assertAlmostEqual(datos["teorica"], 0.4842552, places=6)
        self.assertEqual(len(datos["contribuciones"]), 5)

    def test_prediccion_de_envio_critico_sugiere_acciones(self):
        critico = {"distancia_km": 1450, "peso_kg": 38, "trafico": 10, "preparacion_horas": 11, "paquetes": 20}
        datos = self.post("/api/prediccion", critico).get_json()
        self.assertEqual(datos["rf"]["prediccion"], 1)
        self.assertEqual(len(datos["acciones"]), 2)

    def test_prediccion_valida_los_datos(self):
        for cambio, mensaje in [({"distancia_km": 5000}, "entre 1 y 1500"), ({"trafico": 2.5}, "entero"),
                                ({"peso_kg": "abc"}, "número"), ({"paquetes": None}, "número")]:
            respuesta = self.post("/api/prediccion", {**ENVIO, **cambio})
            self.assertEqual(respuesta.status_code, 400, cambio)
            self.assertIn(mensaje, respuesta.get_json()["mensaje"], cambio)

    def test_tareas_validan_parametros(self):
        self.assertEqual(self.post("/api/tareas", {"actividad": "desconocida"}).status_code, 400)
        self.assertEqual(self.post("/api/tareas", {"actividad": "datos", "envios": 10}).status_code, 400)
        self.assertEqual(self.post("/api/tareas", {"actividad": "todo", "epocas": 99}).status_code, 400)

    def test_tarea_en_segundo_plano(self):
        gestor = GestorTareas(self.rutas)
        app = crear_app(self.rutas, gestor=gestor, pruebas=True)
        cliente = app.test_client()
        token = re.search(r'csrf-token" content="(\w+)"', cliente.get("/").get_data(as_text=True)).group(1)
        respuesta = cliente.post("/api/tareas", json={"actividad": "verificacion"}, headers={"X-CSRF-Token": token})
        self.assertEqual(respuesta.status_code, 202)
        limite = time.time() + 60
        while gestor.ocupado() and time.time() < limite:
            time.sleep(0.2)
        tarea = cliente.get("/api/tareas/actual").get_json()["tarea"]
        self.assertEqual(tarea["estado"], "completada", tarea)
        self.assertTrue(any("VERIFICACIÓN" in linea for linea in tarea["registro"]))

        gestor.actual = Tarea("datos", "Generación de datos")      # simula una tarea en curso
        ocupado = cliente.post("/api/tareas", json={"actividad": "kmeans"}, headers={"X-CSRF-Token": token})
        self.assertEqual(ocupado.status_code, 409)
        self.assertIn("Ya se está ejecutando", ocupado.get_json()["mensaje"])

    def test_funciones_auxiliares(self):
        self.assertEqual(validar_envio({k: str(v) for k, v in ENVIO.items()})["trafico"], 5)
        self.assertEqual(contribuciones(ENVIO)[0]["variable"], "distancia_km")
        self.assertAlmostEqual(ajustar_a_proporcion(0.5, 0.9), 0.9)
        self.assertEqual(ajustar_a_proporcion(1.0, 0.9), 1.0)


if __name__ == "__main__":
    unittest.main()
