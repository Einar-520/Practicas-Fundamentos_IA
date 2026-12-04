"""RRHH Micro · servidor web.

    python app.py                     -> http://127.0.0.1:5000
    RRHH_PUERTO=5050 python app.py    otro puerto
    RRHH_HOST=0.0.0.0 python app.py   aceptar conexiones de otros equipos de la red
    RRHH_FECHA="2026-12-03 13:00" python app.py   reloj detenido (demostraciones y capturas)

Toda la lógica está en el paquete rrhh/ (crear_app); este archivo solo arranca el servidor.
"""
import os

from rrhh import cfg, crear_app
from rrhh.utilidades import reloj_fijo

app = crear_app()

if __name__ == "__main__":
    print(f"RRHH Micro en http://{cfg.HOST}:{cfg.PUERTO}  (Ctrl+C para detener)")
    if reloj_fijo():
        print(f"Aviso: reloj detenido en {reloj_fijo():%Y-%m-%d %H:%M} por RRHH_FECHA; quítala para usar la hora real.")
    app.run(host=cfg.HOST, port=cfg.PUERTO, debug=os.getenv("RRHH_DEBUG") == "1", threaded=True)
