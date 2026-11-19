"""Testes do lançador: lista de pacotes apt do README igual à do `scripts/bootstrap.py`."""

import importlib.util
from pathlib import Path

RAIZ = Path(__file__).parent.parent


def test_pacotes_apt_do_readme_iguais_aos_do_lancador():
    spec = importlib.util.spec_from_file_location("bootstrap", RAIZ / "scripts" / "bootstrap.py")
    bootstrap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(bootstrap)
    assert f"sudo apt install {bootstrap.PACOTES_APT}" in (RAIZ / "README.md").read_text(encoding="utf-8")
