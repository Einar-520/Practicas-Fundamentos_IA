"""Interfaz web: páginas, seguridad (CSRF y encabezados), formularios y descargas CSV."""
import re
import unittest
from datetime import timedelta

from tests.base import empleado, formulario_valido, mongomock, nueva_base

from rrhh import crear_app
from rrhh.db import ConfiguracionFaltante
from rrhh.utilidades import hoy

TOKEN = "token-de-prueba"


def siguiente_habil(dias: int):
    fecha = hoy() + timedelta(days=dias)
    while fecha.weekday() > 4:
        fecha += timedelta(days=1)
    return fecha


@unittest.skipIf(mongomock is None, "mongomock no está instalado")
class PruebasWeb(unittest.TestCase):
    def setUp(self):
        self.db = nueva_base()
        self.app = crear_app(db=self.db, configuracion={"TESTING": True, "SECRET_KEY": "pruebas"})
        self.cliente = self.app.test_client()
        with self.cliente.session_transaction() as sesion:
            sesion["csrf"] = TOKEN
        self.ana = empleado(self.db, "Anabel Quintero Solís")

    def enviar(self, ruta, datos=None, **kw):
        return self.cliente.post(ruta, data={"csrf_token": TOKEN, **(datos or {})}, **kw)

    def test_todas_las_paginas_responden(self):
        eid = self.ana["_id"]
        for ruta in ["/", "/empleados/", "/empleados/?q=quintero&departamento=Ventas&estado=activos&pagina=1",
                     "/empleados/?pagina=999", "/empleados/nuevo", f"/empleados/{eid}", f"/empleados/{eid}/editar",
                     "/asistencia/", "/asistencia/?departamento=Sistemas", "/permisos/", f"/permisos/?empleado={eid}",
                     "/permisos/?estado=Pendiente&buscar=bru", "/reportes/", "/reportes/nomina", "/reportes/atlas"]:
            with self.subTest(ruta=ruta):
                respuesta = self.cliente.get(ruta)
                self.assertEqual(respuesta.status_code, 200)
                html = respuesta.get_data(as_text=True)
                self.assertNotRegex(html, r'\sstyle="', "la CSP no permite estilos en línea")
                self.assertNotRegex(html, r"<script>|\son[a-z]+=", "la CSP no permite JavaScript en línea")

    def test_encabezados_de_seguridad(self):
        encabezados = self.cliente.get("/").headers
        self.assertIn("default-src 'self'", encabezados["Content-Security-Policy"])
        self.assertEqual(encabezados["X-Frame-Options"], "DENY")
        self.assertEqual(encabezados["X-Content-Type-Options"], "nosniff")

    def test_post_sin_token_csrf_se_rechaza(self):
        respuesta = self.cliente.post(f"/asistencia/{self.ana['_id']}/entrada")
        self.assertEqual(respuesta.status_code, 400)
        self.assertEqual(self.db.asistencias.count_documents({}), 0)
        respuesta = self.cliente.post("/empleados/nuevo", data={**formulario_valido(), "csrf_token": "otro"})
        self.assertEqual(respuesta.status_code, 400)

    def test_alta_y_edicion_de_empleado(self):
        respuesta = self.enviar("/empleados/nuevo", formulario_valido(salario="abc", rfc="123"))
        self.assertEqual(respuesta.status_code, 422)
        html = respuesta.get_data(as_text=True)
        self.assertIn("Revisa 2 campos", html)
        self.assertIn('value="Carla Méndez Ruiz"', html)                  # conserva lo escrito
        respuesta = self.enviar("/empleados/nuevo", formulario_valido())
        self.assertEqual(respuesta.status_code, 302)
        nueva = self.db.empleados.find_one({"nombre": "Carla Méndez Ruiz"})
        self.assertTrue(nueva["activo"])
        self.assertIn(str(nueva["_id"]), respuesta.headers["Location"])
        repetido = self.enviar("/empleados/nuevo", formulario_valido(nombre="Otra Persona"))
        self.assertIn("Ya hay un empleado registrado con ese correo", repetido.get_data(as_text=True))
        self.enviar(f"/empleados/{nueva['_id']}/editar", formulario_valido(puesto="Contadora general", turno="Mixto"))
        editada = self.db.empleados.find_one({"_id": nueva["_id"]})
        self.assertEqual((editada["puesto"], editada["turno"]), ("Contadora general", "Mixto"))

    def test_baja_reactivacion_y_eliminacion(self):
        ruta = f"/empleados/{self.ana['_id']}"
        self.enviar(f"{ruta}/estado?pagina=2&q=ana")
        self.assertFalse(self.db.empleados.find_one({"_id": self.ana["_id"]})["activo"])
        respuesta = self.enviar(f"{ruta}/estado?desde=ficha")
        self.assertTrue(respuesta.headers["Location"].endswith(ruta))
        self.assertTrue(self.db.empleados.find_one({"_id": self.ana["_id"]})["activo"])
        self.enviar(f"{ruta}/eliminar")
        self.assertIsNone(self.db.empleados.find_one({"_id": self.ana["_id"]}))
        self.assertEqual(self.cliente.get(ruta).status_code, 404)

    def test_asistencia_desde_la_web(self):
        ruta = f"/asistencia/{self.ana['_id']}"
        respuesta = self.enviar(f"{ruta}/entrada?pagina=1&departamento=Ventas", follow_redirects=True)
        self.assertIn("Entrada de Anabel Quintero Solís", respuesta.get_data(as_text=True))
        respuesta = self.enviar(f"{ruta}/entrada", follow_redirects=True)
        self.assertIn("ya registró su entrada hoy", respuesta.get_data(as_text=True))
        self.assertEqual(self.db.asistencias.count_documents({}), 1)
        self.enviar(f"{ruta}/salida")
        self.assertIsNotNone(self.db.asistencias.find_one({})["salida"])

    def test_permisos_desde_la_web(self):
        inicio = siguiente_habil(7)
        datos = {"empleado_id": str(self.ana["_id"]), "tipo": "Permiso", "inicio": inicio.isoformat(),
                 "fin": inicio.isoformat(), "motivo": "Trámite"}
        respuesta = self.enviar("/permisos/", datos)
        self.assertEqual(respuesta.status_code, 302)
        traslape = self.enviar("/permisos/", datos)
        self.assertEqual(traslape.status_code, 422)
        self.assertIn("Se cruza", traslape.get_data(as_text=True))
        pid = self.db.permisos.find_one({})["_id"]
        self.enviar(f"/permisos/{pid}/aprobar")
        respuesta = self.enviar(f"/permisos/{pid}/rechazar", follow_redirects=True)
        self.assertIn("ya había sido resuelta", respuesta.get_data(as_text=True))
        self.assertEqual(self.db.permisos.find_one({})["estado"], "Aprobado")
        self.assertEqual(self.enviar(f"/permisos/{pid}/borrar").status_code, 404)

    def test_descargas_csv(self):
        self.enviar(f"/asistencia/{self.ana['_id']}/entrada")
        respuesta = self.cliente.get("/reportes/asistencia.csv")
        self.assertEqual(respuesta.mimetype, "text/csv")
        texto = respuesta.get_data(as_text=True)
        self.assertTrue(texto.startswith("﻿fecha,empleado"))
        self.assertIn("Anabel Quintero Solís", texto)
        nomina = self.cliente.get("/reportes/nomina.csv?departamento=Ventas").get_data(as_text=True)
        self.assertEqual(len(nomina.strip().splitlines()) - 1,
                         self.db.empleados.count_documents({"activo": True, "departamento": "Ventas"}))
        self.assertEqual(self.cliente.get("/reportes/asistencia.csv?desde=2026-01-01&hasta=2026-12-31").status_code, 400)

    def test_identificadores_invalidos(self):
        self.assertEqual(self.cliente.get("/empleados/no-existe").status_code, 404)
        self.assertEqual(self.cliente.get("/empleados/000000000000000000000000").status_code, 404)
        self.assertEqual(self.enviar("/asistencia/xyz/entrada").status_code, 404)

    def test_sin_configuracion_de_atlas(self):
        def falla():
            raise ConfiguracionFaltante("Faltan MONGO_USER, MONGO_PASSWORD, MONGO_CLUSTER en el .env")

        app = crear_app(configuracion={"TESTING": True})
        app.extensions["rrhh_db"] = falla
        respuesta = app.test_client().get("/")
        self.assertEqual(respuesta.status_code, 503)
        self.assertIn("Falta configurar MongoDB Atlas", respuesta.get_data(as_text=True))
        self.assertTrue(re.search(r"Network Access", respuesta.get_data(as_text=True)))


if __name__ == "__main__":
    unittest.main()
