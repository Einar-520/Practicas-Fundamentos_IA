"""Módulo de usuarios: generación, inserción por bloques, consulta y página web.

Se usa mongomock (una base MongoDB en memoria), así las pruebas no tocan Atlas.
"""
import re
import shutil
import tempfile
import time
import unittest
from pathlib import Path

from logistica import almacen, usuarios
from logistica.configuracion import Rutas

from .utilidades import proyecto_entrenado, silencio

try:
    import mongomock
except ImportError:
    mongomock = None

CANTIDAD = 300
BLOQUE = 80


def coleccion_nueva():
    return mongomock.MongoClient()["logistica_pruebas"]["usuarios"]


@unittest.skipIf(mongomock is None, "mongomock no está instalado (python -m pip install mongomock)")
class PruebasUsuarios(unittest.TestCase):
    def setUp(self):
        carpeta = Path(tempfile.mkdtemp(prefix="usuarios_pruebas_"))
        self.addCleanup(shutil.rmtree, carpeta, ignore_errors=True)
        self.rutas = Rutas(carpeta)
        self.col = coleccion_nueva()

    def insertar(self, cantidad=CANTIDAD, avisos=None):
        avisar = avisos.append if avisos is not None else silencio
        return usuarios.insertar(self.col, cantidad, bloque=BLOQUE, avisar=avisar, rutas=self.rutas)

    def test_generacion_determinista_y_valida(self):
        lote = usuarios.generar(0, 1_000)
        self.assertEqual(lote, usuarios.generar(0, 1_000))
        self.assertEqual(usuarios.crear_usuario(573), lote[573])
        self.assertEqual(len({u["folio"] for u in lote}), 1_000)
        self.assertEqual(len({u["correo"] for u in lote}), 1_000)
        for u in lote:
            self.assertIn(u["tipo"], usuarios.TIPOS)
            self.assertRegex(u["telefono"], r"^\d{10}$")
            self.assertRegex(u["correo"], r"^[a-z.]+\d+@(correo|empresa)\.example$")
            _, minimo, maximo, _ = usuarios.TIPOS[u["tipo"]]
            self.assertTrue(minimo <= u["envios_mes"] <= maximo)
            self.assertEqual("empresa" in u, u["tipo"] != "Particular")
        self.assertEqual(lote[0]["folio"], "USR-000001")

    def test_insercion_por_bloques(self):
        avisos = []
        resumen = self.insertar(avisos=avisos)
        self.assertEqual(self.col.count_documents({}), CANTIDAD)
        self.assertEqual(resumen["insertados"], CANTIDAD)
        self.assertEqual(resumen["bloques"], 4)
        self.assertEqual(sum(t["usuarios"] for t in resumen["por_tipo"]), CANTIDAD)
        self.assertGreater(resumen["docs_por_segundo"], 0)
        self.assertEqual(len([a for a in avisos if a.startswith("  bloque")]), 4)
        self.assertIn("folio_unico", self.col.index_information())
        self.assertEqual(almacen.leer_metricas(self.rutas)["usuarios"]["lote_total"], CANTIDAD)

    def test_carga_idempotente_y_reanudable(self):
        primera = self.insertar()
        segunda = self.insertar()           # ya estaban todos: no inserta nada
        self.assertEqual(self.col.count_documents({}), CANTIDAD)
        self.assertEqual(segunda["segundos"], primera["segundos"])   # conserva la medición original
        self.col.delete_many({"folio": {"$gt": "USR-000250"}})       # simula una carga interrumpida
        avisos = []
        tercera = self.insertar(avisos=avisos)
        self.assertEqual(tercera["insertados"], 50)
        self.assertTrue(any("se continúa desde USR-000251" in a for a in avisos))
        self.col.delete_many({"folio": {"$in": ["USR-000010", "USR-000177"]}})   # huecos en medio
        self.assertEqual(self.insertar()["insertados"], 2)
        self.assertEqual(self.col.count_documents({}), CANTIDAD)

    def test_limite_de_espacio(self):
        original = usuarios.uso_cluster_mb
        usuarios.uso_cluster_mb = lambda _conexion: 400.0
        self.addCleanup(setattr, usuarios, "uso_cluster_mb", original)
        with self.assertRaisesRegex(RuntimeError, "límite de seguridad"):
            self.insertar()
        self.assertEqual(self.col.count_documents({}), 0)

    def test_busqueda_y_paginacion(self):
        self.insertar()
        pagina1 = usuarios.buscar(self.col, pagina=1, por_pagina=25)
        pagina2 = usuarios.buscar(self.col, pagina=2, por_pagina=25)
        self.assertEqual(pagina1["total"], CANTIDAD)
        self.assertEqual(pagina1["paginas"], CANTIDAD // 25)
        self.assertEqual(pagina2["usuarios"][0]["folio"], "USR-000026")
        self.assertNotIn("_id", pagina1["usuarios"][0])
        pymes = usuarios.buscar(self.col, tipo="PyME")
        self.assertTrue(pymes["total"] and all(u["tipo"] == "PyME" for u in pymes["usuarios"]))
        self.assertEqual(usuarios.buscar(self.col, texto="usr-000123")["usuarios"][0]["folio"], "USR-000123")
        merida = usuarios.buscar(self.col, texto="mérida")
        self.assertTrue(merida["total"] and all(u["ciudad"] == "Mérida" for u in merida["usuarios"]))
        self.assertEqual(usuarios.buscar(self.col, texto="(*")["total"], 0)   # no rompe la expresión regular
        self.assertEqual(usuarios.buscar(self.col, pagina=10_000)["pagina"], CANTIDAD // 25)


@unittest.skipIf(mongomock is None, "mongomock no está instalado (python -m pip install mongomock)")
class PruebasPaginaUsuarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from web import crear_app

        cls.rutas, _ = proyecto_entrenado()
        cls.col = coleccion_nueva()
        cls.app = crear_app(cls.rutas, pruebas=True, coleccion_usuarios=lambda: cls.col)

    def setUp(self):
        self.cliente = self.app.test_client()
        html = self.cliente.get("/usuarios").get_data(as_text=True)
        self.token = re.search(r'name="csrf-token" content="(\w+)"', html).group(1)

    def test_insertar_desde_la_web_y_consultar(self):
        respuesta = self.cliente.post("/api/tareas", json={"actividad": "usuarios", "cantidad": 200})
        self.assertEqual(respuesta.status_code, 403)                  # sin token CSRF
        respuesta = self.cliente.post("/api/tareas", json={"actividad": "usuarios", "cantidad": 200},
                                      headers={"X-CSRF-Token": self.token})
        self.assertEqual(respuesta.status_code, 202)
        for _ in range(200):
            tarea = self.cliente.get("/api/tareas/actual").get_json()["tarea"]
            if tarea["estado"] != "en_curso":
                break
            time.sleep(0.05)
        self.assertEqual(tarea["estado"], "completada", tarea["registro"])
        self.assertEqual(self.col.count_documents({}), 200)

        html = self.cliente.get("/usuarios?q=USR-000042").get_data(as_text=True)
        self.assertIn("USR-000042", html)
        self.assertIn("Documento de ejemplo", html)
        html = self.cliente.get("/usuarios?pagina=3&tipo=Particular").get_data(as_text=True)
        self.assertIn('aria-current="page">3<', html)
        self.assertEqual(self.cliente.get("/usuarios?pagina=abc").status_code, 200)

    def test_sin_conexion(self):
        from web import crear_app

        def falla():
            raise usuarios.ConfiguracionFaltante("Faltan MONGO_USER en .env.")

        cliente = crear_app(self.rutas, pruebas=True, coleccion_usuarios=falla).test_client()
        respuesta = cliente.get("/usuarios")
        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("Sin conexión con MongoDB", respuesta.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
