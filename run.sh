#!/usr/bin/env bash
# Equivalente ao run.bat: cria o venv, instala as dependências e abre o app.
set -e
cd "$(dirname "$0")"
[ -d .venv ] || python3 -m venv .venv
source .venv/bin/activate
pip install -q -r requirements.txt
PYTHONPATH=src python -m pdi
