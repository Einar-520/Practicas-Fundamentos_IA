#!/usr/bin/env bash
# RRHH Micro · atajos (desde cualquier carpeta)
#   bash ejecutar.sh web               servidor en http://127.0.0.1:5000
#   bash ejecutar.sh indices           crea los índices en Atlas
#   bash ejecutar.sh carga [N]         insertar_100k.py: 100,000 empleados (lote carga_masiva_practica22)
#   bash ejecutar.sh demo [--borrar]   asistencias y permisos de ejemplo (lote demo_manual)
#   bash ejecutar.sh pruebas           pruebas automáticas con mongomock (sin internet)
#   bash ejecutar.sh manuales [tipo]   docs/Manual_Tecnico.pdf y docs/Manual_Usuario.pdf (tipo: tecnico | usuario)
set -euo pipefail
cd "$(dirname "$0")"

# Intérprete: RRHH_PYTHON, el .venv de la práctica o el del repositorio
interprete="${RRHH_PYTHON:-}"
if [[ -z "$interprete" ]]; then
  for candidato in .venv/bin/python ../../../.venv/bin/python; do
    if [[ -x "$candidato" ]]; then interprete="$candidato"; break; fi
  done
fi
interprete="${interprete:-python3}"

accion="${1:-web}"
shift || true
case "$accion" in
  web)      exec "$interprete" app.py ;;
  indices)  exec "$interprete" crear_indices.py ;;
  carga)    exec "$interprete" insertar_100k.py "$@" ;;
  demo)     exec "$interprete" datos_demo.py "$@" ;;
  pruebas)  exec "$interprete" -m unittest discover -s tests -t . "$@" ;;
  manuales) exec "$interprete" docs/generar_manuales.py "$@" ;;
  *)        sed -n '2,8p' "$0"; exit 1 ;;
esac
