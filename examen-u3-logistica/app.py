# ============================================================
# LOGISTICA MEXICANA S.A. DE C.V.
# SISTEMA INTELIGENTE DE DISTRIBUCION - INTERFAZ WEB (Flask)
#
#   python app.py            -> http://127.0.0.1:5310
#   LOGISTICA_HOST=0.0.0.0   -> acepta conexiones de otros equipos
#   LOGISTICA_PUERTO=8080    -> cambia el puerto
# ============================================================
"""Inicia el servidor web del sistema."""
import os
import threading

from logistica import agrupamiento, bosque_aleatorio, red_convolucional
from logistica import configuracion as cfg
from web import crear_app

app = crear_app()


def precargar_modelos():
    """Carga los modelos en segundo plano para que la primera predicción sea rápida."""
    for cargar in (bosque_aleatorio.cargar_modelo, agrupamiento.cargar_modelos, red_convolucional.cargar_red):
        try:
            if cargar is red_convolucional.cargar_red and not red_convolucional.torch_disponible():
                continue
            cargar(cfg.RUTAS)
        except FileNotFoundError:
            pass  # la actividad aún no se ejecuta


if __name__ == "__main__":
    cfg.RUTAS.crear_carpetas()
    threading.Thread(target=precargar_modelos, name="precarga", daemon=True).start()
    host = os.getenv("LOGISTICA_HOST", "127.0.0.1")
    print(f"{cfg.SISTEMA} · {cfg.EMPRESA}")
    print(f"Abre http://{'127.0.0.1' if host == '0.0.0.0' else host}:{cfg.PUERTO} en el navegador (Ctrl+C para salir).")
    app.run(host=host, port=cfg.PUERTO, debug=False, threaded=True, use_reloader=False)
