#!/usr/bin/env bash
# Sistema Inteligente de Distribución · Logística Mexicana S.A. de C.V.
#   bash examen-u3-logistica/ejecutar.sh web                 interfaz web (puerto 5310)
#   bash examen-u3-logistica/ejecutar.sh consola [opciones]  las 5 actividades en la terminal
#   bash examen-u3-logistica/ejecutar.sh usuarios [cantidad] 100,000 usuarios en MongoDB Atlas
#   bash examen-u3-logistica/ejecutar.sh pruebas             pruebas automáticas
#   bash examen-u3-logistica/ejecutar.sh manuales            genera los PDF de docs/
# Intérprete: $LOGISTICA_PYTHON, luego .venv del examen, luego .venv del repositorio.
set -euo pipefail
directorio="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
proyecto="$(cd -- "$directorio/.." && pwd)"

interprete="${LOGISTICA_PYTHON:-}"
for candidato in "$directorio/.venv/bin/python" "$proyecto/.venv/bin/python"; do
  if [[ -z "$interprete" && -x "$candidato" ]]; then
    interprete="$candidato"
  fi
done
interprete="${interprete:-python3}"

accion="${1:-}"
[[ $# -gt 0 ]] && shift
cd "$directorio"
case "$accion" in
  web)      exec "$interprete" app.py "$@" ;;
  consola)  exec "$interprete" main.py "$@" ;;
  usuarios) exec "$interprete" main.py --usuarios "$@" ;;
  pruebas)  exec "$interprete" -m unittest -v "$@" ;;
  manuales) exec "$interprete" docs/generar_manuales.py "$@" ;;
  *)
    echo "Uso: bash examen-u3-logistica/ejecutar.sh web|consola|usuarios|pruebas|manuales [opciones]"
    exit 2 ;;
esac
