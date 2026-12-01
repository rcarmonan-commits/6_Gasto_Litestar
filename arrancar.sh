#!/usr/bin/env sh
# Arranque con una sola orden en Linux, macOS o Git Bash.
#
#   ./arrancar.sh            -> sin Docker: Python + SQLite (data/gastos.db)
#   ./arrancar.sh docker     -> Docker: API + MariaDB 11 (docker compose)
#   ./arrancar.sh pruebas    -> ejecuta la suite de pruebas
set -eu
cd "$(dirname "$0")"
MODO="${1:-local}"
PUERTO="${PUERTO:-8000}"

paso() { printf '\n==> %s\n' "$1"; }
falla() { printf '\nERROR: %s\n' "$1" >&2; exit 1; }

if [ "$MODO" = "docker" ]; then
  paso "Modo Docker: API + MariaDB"
  command -v docker >/dev/null 2>&1 || falla "No se encontró Docker. Instálalo desde https://docs.docker.com/get-docker/"
  docker info >/dev/null 2>&1 || falla "Docker está instalado pero apagado. Enciéndelo y repite."
  echo "Cuando aparezca 'API lista', abre http://localhost:8000/docs"
  echo "Cuentas locales: admin / AdminLocal2026  y  maria.demo / DemoLocal2026"
  exec docker compose up --build
fi

paso "Buscando Python 3.12 o posterior"
PY=""
for c in python3.13 python3.12 python3.14 python3 python; do
  if command -v "$c" >/dev/null 2>&1 && "$c" -c "import sys; sys.exit(0 if sys.version_info >= (3,12) and sys.version_info.releaselevel == 'final' else 1)" 2>/dev/null; then
    PY="$c"; break
  fi
done
[ -n "$PY" ] || falla "No hay Python 3.12+. Instálalo (apt install python3.12 python3.12-venv / brew install python@3.13)."
echo "Usando: $PY"

if [ -x .venv/bin/python ]; then VPY=.venv/bin/python
elif [ -x .venv/Scripts/python.exe ]; then VPY=.venv/Scripts/python.exe
else
  paso "Creando el entorno virtual .venv"
  "$PY" -m venv .venv || falla "No se pudo crear el entorno virtual (en Debian/Ubuntu: apt install python3-venv)"
  if [ -x .venv/bin/python ]; then VPY=.venv/bin/python; else VPY=.venv/Scripts/python.exe; fi
fi

REQ=requirements.txt
[ "$MODO" = "pruebas" ] && REQ=requirements-dev.txt
paso "Instalando dependencias ($REQ)"
"$VPY" -m pip install --disable-pip-version-check -q -r "$REQ" || falla "Falló la instalación de dependencias"

if [ "$MODO" = "pruebas" ]; then
  paso "Ejecutando las pruebas"
  exec "$VPY" -m pytest
fi

: "${ADMIN_USERNAME:=admin}"; : "${ADMIN_EMAIL:=admin@local.test}"; : "${ADMIN_PASSWORD:=AdminLocal2026}"
: "${SEED_DEMO:=true}"; : "${DEMO_PASSWORD:=DemoLocal2026}"
export ADMIN_USERNAME ADMIN_EMAIL ADMIN_PASSWORD SEED_DEMO DEMO_PASSWORD

paso "Arrancando en http://localhost:$PUERTO/docs"
echo "Cuentas locales: $ADMIN_USERNAME / $ADMIN_PASSWORD  y  maria.demo / $DEMO_PASSWORD"
exec "$VPY" -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port "$PUERTO"
