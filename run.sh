#!/usr/bin/env bash
# Prepara o ambiente (.venv + dependências) e abre o app. Lógica em scripts/bootstrap.py.
cd "$(dirname "$0")" || exit 1
exec python3 scripts/bootstrap.py "$@"
