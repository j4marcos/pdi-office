"""Prepara o ambiente e abre o aplicativo (usado por run.sh e run.bat).

Cria ``.venv`` se não existir, instala o projeto (``pip install -r requirements.txt``)
só quando ``pyproject.toml`` ou ``requirements.txt`` mudaram desde a última instalação
e executa ``python -m pdi``. Só usa a biblioteca padrão.

Uso: ``python scripts/bootstrap.py [--setup-only] [argumentos do app]``
"""

import hashlib
import subprocess
import sys
import venv
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VENV = RAIZ / ".venv"
PY_VENV = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
CARIMBO = VENV / ".instalado"
ENTRADAS = (RAIZ / "pyproject.toml", RAIZ / "requirements.txt")
MIN_PYTHON = (3, 11)


def _assinatura() -> str:
    """Hash do conteúdo dos arquivos que definem as dependências."""
    h = hashlib.sha256()
    for arq in ENTRADAS:
        h.update(arq.read_bytes())
    return h.hexdigest()


def preparar() -> None:
    """Cria o venv e instala as dependências, se necessário.

    Raises:
        SystemExit: Se o Python for mais antigo que o mínimo suportado ou a instalação falhar.
    """
    if sys.version_info < MIN_PYTHON:
        sys.exit(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ é necessário (encontrado {sys.version.split()[0]}).")
    if not PY_VENV.exists():
        print("Criando ambiente virtual em .venv ...")
        venv.create(VENV, with_pip=True)
    assinatura = _assinatura()
    if CARIMBO.exists() and CARIMBO.read_text() == assinatura:
        return
    print("Instalando dependências (pode demorar na primeira vez) ...")
    subprocess.run([str(PY_VENV), "-m", "pip", "install", "-q", "-r", "requirements.txt"], cwd=RAIZ, check=True)
    CARIMBO.write_text(assinatura)


def main(argv: list[str]) -> int:
    """Prepara o ambiente e, a menos que ``--setup-only`` seja passado, abre o app.

    Args:
        argv: Argumentos da linha de comando (sem o nome do script).

    Returns:
        Código de saída do aplicativo (0 em ``--setup-only``).
    """
    setup_only = "--setup-only" in argv
    args = [a for a in argv if a != "--setup-only"]
    try:
        preparar()
    except subprocess.CalledProcessError as erro:
        print(f"Falha ao instalar as dependências (código {erro.returncode}).", file=sys.stderr)
        return 1
    if setup_only:
        return 0
    return subprocess.call([str(PY_VENV), "-m", "pdi", *args], cwd=RAIZ)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
