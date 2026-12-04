"""Reglas del negocio: validación, vacaciones (LFT), asistencia, permisos y reportes."""
import os
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

from tests.base import HOY, empleado, formulario_valido, momento, mongomock, nueva_base

from rrhh import config as cfg
from rrhh.servicios import asistencia, empleados, panel, permisos
from rrhh.utilidades import ahora, dia_semana, dias_habiles, periodo, reloj_fijo, ventana
from rrhh.web.formato import moneda_compacta


class PruebasCalculos(unittest.TestCase):
    def test_dias_de_vacaciones_segun_la_lft(self):
        esperados = {0: 0, 1: 12, 2: 14, 3: 16, 4: 18, 5: 20, 6: 22, 10: 22, 11: 24, 15: 24, 16: 26, 21: 28, 26: 30, 31: 32}
        for anios, dias in esperados.items():
            self.assertEqual(empleados.dias_por_ley(anios), dias, f"{anios} años")

    def test_dias_habiles_excluyen_fin_de_semana(self):
        self.assertEqual(dias_habiles(date(2026, 12, 4), date(2026, 12, 7)), 2)   # viernes a lunes
        self.assertEqual(dias_habiles(date(2026, 12, 5), date(2026, 12, 6)), 0)   # sábado y domingo
        self.assertEqual(dias_habiles(date(2026, 12, 7), date(2026, 12, 4)), 0)   # rango invertido

    def test_antiguedad_en_texto(self):
        self.assertEqual(empleados.antiguedad("2023-05-10", date(2026, 12, 3)), "3 años 6 meses")
        self.assertEqual(empleados.antiguedad("2026-11-20", date(2026, 12, 3)), "0 meses")
        self.assertEqual(empleados.antiguedad("2025-12-03", date(2026, 12, 3)), "1 año")

    def test_ventana_de_paginas(self):
        self.assertEqual(ventana(1, 1), [1])
        self.assertEqual(ventana(50, 4000), [1, None, 48, 49, 50, 51, 52, None, 4000])
        self.assertEqual(ventana(2, 5), [1, 2, 3, 4, 5])

    def test_retardo_respeta_la_tolerancia(self):
        nueve = cfg.TURNOS["Matutino"][0]
        self.assertEqual(asistencia.minutos_retardo("09:10", nueve), 0)
        self.assertEqual(asistencia.minutos_retardo("09:11", nueve), 11)
        self.assertEqual(asistencia.minutos_retardo("08:45", nueve), 0)

    def test_estado_de_la_jornada(self):
        self.assertEqual(asistencia.estado(None), ("Sin registro", "neutra"))
        self.assertEqual(asistencia.estado({"entrada": "09:02", "retardo_min": 0}), ("En turno", "info"))
        self.assertEqual(asistencia.estado({"retardo_min": 25})[1], "aviso")
        self.assertEqual(asistencia.estado({"salida": "17:05", "retardo_min": 0}), ("Jornada completa", "ok"))
        self.assertEqual(asistencia.estado({"salida": "17:05", "retardo_min": 25}), ("Completa · 25 min tarde", "aviso"))

    def test_reloj_fijo_para_demostraciones(self):
        with mock.patch.dict(os.environ, {"RRHH_FECHA": "2026-12-03 09:30"}):
            self.assertEqual(ahora(), datetime(2026, 12, 3, 9, 30))
        with mock.patch.dict(os.environ, {"RRHH_FECHA": "2026-12-03"}):
            self.assertEqual(ahora(), datetime(2026, 12, 3, 13, 0))
        with mock.patch.dict(os.environ, {"RRHH_FECHA": "mañana"}):
            self.assertIsNone(reloj_fijo())

    def test_formatos_cortos(self):
        self.assertEqual(periodo("2026-12-07", "2026-12-07"), "7 dic 2026")
        self.assertEqual(periodo("2026-12-15", "2026-12-21"), "15–21 dic 2026")
        self.assertEqual(periodo("2026-11-25", "2026-12-01"), "25 nov – 1 dic 2026")
        self.assertEqual(periodo("2026-12-28", "2027-01-04"), "28 dic 2026 – 4 ene 2027")
        self.assertEqual(dia_semana("2026-11-25"), "Mié 25 nov")
        self.assertEqual(moneda_compacta(1_296_896_300), "$1,296.9 M")
        self.assertEqual(moneda_compacta(14_433.85), "$14,433.85")
        self.assertEqual(moneda_compacta(None), "—")


class PruebasValidacion(unittest.TestCase):
    def test_formulario_valido_se_normaliza(self):
        doc, errores = empleados.validar(formulario_valido(), HOY)
        self.assertEqual(errores, {})
        self.assertEqual(doc["telefono"], "5512345678")
        self.assertEqual(doc["rfc"], "MERA900215AB1")
        self.assertEqual(doc["salario_mensual"], 15500.0)

    def test_errores_por_campo(self):
        malo = formulario_valido(nombre="A1", telefono="123", rfc="XYZ", nss="99", salario="0",
                                 departamento="Marketing", fecha_ingreso=(HOY + timedelta(days=1)).isoformat(),
                                 correo="sin-arroba", turno="Nocturno")
        _, errores = empleados.validar(malo, HOY)
        self.assertEqual(set(errores), {"nombre", "telefono", "rfc", "nss", "salario", "departamento",
                                        "fecha_ingreso", "correo", "turno"})

    def test_campos_opcionales_vacios(self):
        _, errores = empleados.validar(formulario_valido(correo="", telefono="", rfc="", nss=""), HOY)
        self.assertEqual(errores, {})


@unittest.skipIf(mongomock is None, "mongomock no está instalado")
class PruebasConBase(unittest.TestCase):
    def setUp(self):
        self.db = nueva_base()
        self.ana = empleado(self.db, "Anabel Quintero Solís")
        self.bruno = empleado(self.db, "Bruno Ibarra Luna")

    def test_empleados_de_la_carga_masiva_se_completan(self):
        legado = self.db.empleados.find_one({"nombre": {"$nin": ["Anabel Quintero Solís", "Bruno Ibarra Luna"]}})
        self.assertNotIn("turno", legado)
        self.assertEqual(empleados.normalizar(legado)["turno"], cfg.TURNO_PREDETERMINADO)
        self.assertEqual(legado["lote"], cfg.LOTE_CARGA)

    def test_busqueda_y_filtros(self):
        todos = empleados.buscar(self.db)
        self.assertEqual(todos.total, 60)
        self.assertEqual(len(todos.elementos), cfg.POR_PAGINA)
        nombres = [e["nombre"] for e in todos.elementos]
        self.assertEqual(nombres, sorted(nombres))
        self.assertEqual(empleados.buscar(self.db, estado="bajas").total, 6)
        self.assertEqual([e["nombre"] for e in empleados.buscar(self.db, q="quintero sol").elementos], ["Anabel Quintero Solís"])
        self.assertEqual(empleados.buscar(self.db, q="(").total, 0)       # re.escape: no rompe la consulta
        ventas = empleados.buscar(self.db, departamento="Ventas")
        self.assertTrue(all(e["departamento"] == "Ventas" for e in ventas.elementos))
        ultima = empleados.buscar(self.db, pagina=99)
        self.assertEqual((ultima.pagina, ultima.desde, ultima.hasta), (3, 51, 60))

    def test_correo_repetido(self):
        self.assertTrue(empleados.correo_en_uso(self.db, self.ana["correo"]))
        self.assertFalse(empleados.correo_en_uso(self.db, self.ana["correo"], excluir=self.ana["_id"]))

    def test_saldo_de_vacaciones(self):
        saldo = empleados.vacaciones(self.db, self.ana, HOY)
        self.assertEqual((saldo["anios"], saldo["dias_ley"], saldo["disponibles"]), (3, 16, 16))
        self.assertEqual(saldo["prima"], round(12_000 / 30 * 16 * 0.25, 2))
        for inicio, fin, estado in (("2026-12-07", "2026-12-11", "Aprobado"), ("2026-12-14", "2026-12-16", "Pendiente")):
            sol, errores, _ = permisos.validar(self.db, {"empleado_id": str(self.ana["_id"]), "tipo": "Vacaciones",
                                                         "inicio": inicio, "fin": fin}, HOY)
            self.assertEqual(errores, {})
            sol["estado"] = estado
            permisos.crear(self.db, sol)
        saldo = empleados.vacaciones(self.db, self.ana, HOY)
        self.assertEqual((saldo["tomados"], saldo["pendientes"], saldo["disponibles"]), (5, 3, 8))

    def test_asistencia_entrada_y_salida(self):
        ok, mensaje = asistencia.registrar_entrada(self.db, self.ana, momento(9, 25))
        self.assertTrue(ok)
        self.assertIn("25 min de retardo", mensaje)
        ok, mensaje = asistencia.registrar_entrada(self.db, self.ana, momento(9, 30))
        self.assertFalse(ok)                               # índice único (empleado, fecha)
        self.assertIn("ya registró", mensaje)
        self.assertTrue(asistencia.registrar_salida(self.db, self.ana, momento(17, 40))[0])
        registro = self.db.asistencias.find_one({"empleado_id": self.ana["_id"]})
        self.assertEqual((registro["salida"], registro["minutos_trabajados"]), ("17:40", 495))
        self.assertFalse(asistencia.registrar_salida(self.db, self.ana, momento(18, 0))[0])
        self.assertFalse(asistencia.registrar_salida(self.db, self.bruno, momento(18, 0))[0])   # sin entrada

    def test_empleado_dado_de_baja_no_registra(self):
        baja = self.db.empleados.find_one({"activo": False})
        ok, mensaje = asistencia.registrar_entrada(self.db, baja, momento(9, 0))
        self.assertFalse(ok)
        self.assertIn("baja", mensaje)

    def test_reglas_de_permisos(self):
        base = {"empleado_id": str(self.ana["_id"]), "tipo": "Permiso"}
        _, errores, _ = permisos.validar(self.db, {**base, "inicio": "2026-12-05", "fin": "2026-12-06"}, HOY)
        self.assertIn("días laborales", errores["fechas"])
        _, errores, _ = permisos.validar(self.db, {**base, "inicio": "2026-12-10", "fin": "2026-12-08"}, HOY)
        self.assertIn("anterior", errores["fechas"])
        _, errores, _ = permisos.validar(self.db, {**base, "inicio": "2026-10-01", "fin": "2026-10-02"}, HOY)
        self.assertIn("últimos", errores["fechas"])
        _, errores, _ = permisos.validar(self.db, {**base, "empleado_id": "no-es-id", "inicio": "2026-12-08",
                                                   "fin": "2026-12-08"}, HOY)
        self.assertIn("empleado_id", errores)
        sol, errores, _ = permisos.validar(self.db, {**base, "inicio": "2026-12-08", "fin": "2026-12-09"}, HOY)
        self.assertEqual((errores, sol["dias"], sol["nombre"]), ({}, 2, "Anabel Quintero Solís"))
        permisos.crear(self.db, sol)
        _, errores, _ = permisos.validar(self.db, {**base, "inicio": "2026-12-09", "fin": "2026-12-10"}, HOY)
        self.assertIn("Se cruza", errores["fechas"])
        _, errores, _ = permisos.validar(self.db, {**base, "tipo": "Vacaciones", "inicio": "2026-12-14",
                                                   "fin": "2027-01-08"}, HOY)
        self.assertIn("solo tiene 16", errores["fechas"])
        _, errores, _ = permisos.validar(self.db, {"empleado_id": str(self.bruno["_id"]), "tipo": "Vacaciones",
                                                   "inicio": "2026-12-14", "fin": "2026-12-15"}, HOY)
        self.assertIn("al cumplir un año", errores["tipo"])

    def test_una_solicitud_se_resuelve_una_sola_vez(self):
        sol, _, _ = permisos.validar(self.db, {"empleado_id": str(self.ana["_id"]), "tipo": "Permiso",
                                               "inicio": "2026-12-08", "fin": "2026-12-08"}, HOY)
        pid = permisos.crear(self.db, sol)
        self.assertTrue(permisos.resolver(self.db, pid, "Aprobado"))
        self.assertFalse(permisos.resolver(self.db, pid, "Rechazado"))
        self.assertFalse(permisos.resolver(self.db, pid, "Borrado"))
        self.assertEqual(self.db.permisos.find_one({"_id": pid})["estado"], "Aprobado")
        self.assertEqual(permisos.conteos(self.db)["Aprobado"], 1)
        self.assertEqual([p["nombre"] for p in permisos.ausentes(self.db, date(2026, 12, 8))], ["Anabel Quintero Solís"])

    def test_eliminar_borra_asistencia_y_permisos(self):
        asistencia.registrar_entrada(self.db, self.ana, momento(9, 0))
        sol, _, _ = permisos.validar(self.db, {"empleado_id": str(self.ana["_id"]), "tipo": "Permiso",
                                               "inicio": "2026-12-08", "fin": "2026-12-08"}, HOY)
        permisos.crear(self.db, sol)
        self.assertEqual(empleados.eliminar(self.db, self.ana["_id"]), {"empleados": 1, "asistencias": 1, "permisos": 1})

    def test_indicadores_y_reportes(self):
        asistencia.registrar_entrada(self.db, self.ana, momento(9, 0))
        asistencia.registrar_entrada(self.db, self.bruno, momento(9, 40))
        asistencia.registrar_salida(self.db, self.ana, momento(17, 0))
        d = panel.indicadores(self.db, HOY)
        self.assertEqual(d["resumen"]["total"], 60)
        self.assertEqual(d["resumen"]["activos"], 54)
        self.assertEqual(sum(x["activos"] for x in d["departamentos"]), 54)
        self.assertEqual(sum(t["n"] for t in d["tramos"]), 54)
        self.assertEqual((d["dia"]["registros"], d["dia"]["retardos"], d["dia"]["completas"]), (2, 1, 1))
        nomina = sum(e["salario_mensual"] for e in self.db.empleados.find({"activo": True}))
        self.assertAlmostEqual(d["resumen"]["nomina"], nomina)
        reporte = asistencia.reporte(self.db, HOY - timedelta(days=6), HOY)
        self.assertEqual((reporte["registros"], reporte["retardos"], reporte["puntualidad"]), (2, 1, 50.0))
        self.assertEqual(reporte["frecuentes"][0]["nombre"], "Bruno Ibarra Luna")
        filas = list(asistencia.filas_csv(self.db, HOY, HOY))
        self.assertEqual(len(filas), 3)
        self.assertEqual(filas[1][:5], ["2026-12-03", "Anabel Quintero Solís", "Ventas", "Matutino", "09:00"])
        filas = list(panel.filas_nomina_csv(self.db, "Ventas"))
        self.assertTrue(all(f[1] == "Ventas" for f in filas[1:]))


if __name__ == "__main__":
    unittest.main()
