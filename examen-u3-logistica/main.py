# ============================================================
# LOGISTICA MEXICANA S.A. DE C.V.
# EXAMEN: SISTEMA INTELIGENTE DE DISTRIBUCION
#
# VERSION 2: PROGRAMA MODULAR (consola)
#
#   logistica/configuracion.py     -> Bloque 1: configuracion general
#   logistica/generacion_datos.py  -> Actividad 1
#   logistica/bosque_aleatorio.py  -> Actividad 2: Random Forest
#   logistica/agrupamiento.py      -> Actividad 3: K-Means
#   logistica/red_convolucional.py -> Actividad 4: CNN
#   logistica/verificacion.py      -> Actividad 5
#   logistica/usuarios.py          -> 100,000 usuarios en MongoDB Atlas
#
# Uso:
#   python main.py                         todo, 1,000,000 de envios
#   python main.py --sin-cnn               actividades 1, 2, 3 y 5
#   python main.py --envios 50000          prueba rapida
#   python main.py --solo kmeans           una sola actividad
#   python main.py --usuarios              inserta 100,000 usuarios en Atlas
#   python main.py --usuarios 5000         otra cantidad
# La interfaz web se inicia con:  python app.py
# ============================================================
"""Punto de entrada de consola: las cinco actividades en orden o la carga de usuarios."""
import argparse

from logistica import configuracion as cfg
from logistica import pipeline, verificacion


def main(argumentos=None):
    parser = argparse.ArgumentParser(description="Sistema inteligente de distribución (consola).")
    parser.add_argument("--envios", type=int, default=cfg.TOTAL_ENVIOS, help="Número de envíos a generar.")
    parser.add_argument("--sin-cnn", action="store_true", help="Omite la Actividad 4 (CNN).")
    parser.add_argument("--epocas", type=int, default=cfg.EPOCAS_CNN, help="Épocas de la CNN.")
    parser.add_argument("--solo", choices=list(pipeline.ACTIVIDADES), help="Ejecuta solo una actividad.")
    parser.add_argument("--usuarios", type=int, nargs="?", const=cfg.TOTAL_USUARIOS, metavar="CANTIDAD",
                        help=f"Inserta usuarios en MongoDB Atlas (por omisión {cfg.TOTAL_USUARIOS:,}).")
    opciones = parser.parse_args(argumentos)

    print("=" * 65)
    print("SISTEMA INTELIGENTE DE LOGISTICA")
    print(cfg.EMPRESA.upper())
    print("=" * 65)
    cfg.RUTAS.crear_carpetas()
    cfg.fijar_semillas()

    if opciones.usuarios is not None:
        from logistica import usuarios
        usuarios.ejecutar(cantidad=opciones.usuarios)
        return
    if opciones.solo:
        pipeline.ejecutar_actividad(opciones.solo, envios=opciones.envios, epocas=opciones.epocas)
        return
    resultado = pipeline.ejecutar_todo(envios=opciones.envios, cnn=cfg.EJECUTAR_CNN and not opciones.sin_cnn,
                                       epocas=opciones.epocas)
    verificacion.afirmar(resultado)


if __name__ == "__main__":
    main()
