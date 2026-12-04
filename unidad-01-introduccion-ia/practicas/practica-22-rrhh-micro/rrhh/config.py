"""Configuración central: reglas del negocio, conexión y parámetros de la interfaz.

Todo lo que una microempresa podría querer ajustar (turnos, tolerancia, departamentos,
tipos de permiso) está aquí, en un solo lugar, y no repartido entre rutas y plantillas.
"""
from __future__ import annotations

import os
from datetime import time
from pathlib import Path
from zoneinfo import ZoneInfo

# --- Rutas -----------------------------------------------------------------
RAIZ = Path(__file__).resolve().parent.parent
# Primero el .env de la práctica; si no existe, el de la carpeta de prácticas (compartido)
ARCHIVOS_ENV = [RAIZ / ".env", RAIZ.parent / ".env"]

# --- Identidad -------------------------------------------------------------
SISTEMA = "RRHH Micro"
DESCRIPCION = "Recursos humanos para microempresas"
VERSION = "2.0"

# --- MongoDB Atlas ---------------------------------------------------------
BASE_PREDETERMINADA = "rrhh_micro"
TIEMPO_ESPERA_MS = 6_000
LIMITE_ATLAS_MB = 400          # margen de seguridad del clúster gratuito M0 (512 MB)
LOTE_CARGA = "carga_masiva_practica22"   # lo pone insertar_100k.py en cada empleado
LOTE_DEMO = "demo_manual"                # asistencias y permisos de ejemplo (datos_demo.py)

# --- Fechas y horarios -----------------------------------------------------
ZONA = ZoneInfo(os.getenv("RRHH_ZONA", "America/Mexico_City"))
DIAS_LABORALES = (0, 1, 2, 3, 4)        # lunes a viernes (0 = lunes)
TOLERANCIA_MIN = 10                     # minutos de gracia antes de contar retardo
TURNOS = {                              # nombre -> (entrada, salida)
    "Matutino": (time(9, 0), time(17, 0)),
    "Mixto": (time(11, 0), time(19, 0)),
    "Vespertino": (time(14, 0), time(22, 0)),
}
TURNO_PREDETERMINADO = "Matutino"       # los empleados de la carga masiva no traen turno

# --- Catálogos -------------------------------------------------------------
DEPARTAMENTOS = ["Administración", "Almacén", "Atención", "Sistemas", "Ventas"]
TIPOS_PERMISO = ["Vacaciones", "Permiso", "Incapacidad"]
ESTADOS_PERMISO = ["Pendiente", "Aprobado", "Rechazado"]

# --- Límites de validación -------------------------------------------------
SALARIO_MAXIMO = 500_000
MAX_DIAS_PERMISO = 60                   # duración máxima de una solicitud (días naturales)
DIAS_RETROACTIVOS = 30                  # una incapacidad puede registrarse hasta 30 días después
MAX_DIAS_REPORTE = 92                   # rango máximo del reporte de asistencia
LARGO_MOTIVO = 300

# --- Interfaz --------------------------------------------------------------
POR_PAGINA = 25
OPCIONES_EMPLEADOS = 30                 # empleados en la lista desplegable de permisos
HOST = os.getenv("RRHH_HOST", "127.0.0.1")
PUERTO = int(os.getenv("RRHH_PUERTO", "5000"))


def base_de_datos() -> str:
    return os.getenv("RRHH_DB") or os.getenv("MONGODB_DB") or BASE_PREDETERMINADA
