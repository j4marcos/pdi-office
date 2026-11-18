"""Prepara o ambiente e abre o aplicativo (usado por run.sh e run.bat).

Cria ``.venv`` se não existir, instala o projeto (``pip install -r requirements.txt``)
só quando ``pyproject.toml`` ou ``requirements.txt`` mudaram desde a última instalação
e executa ``python -m pdi``. Só usa a biblioteca padrão.

Uso: ``python scripts/bootstrap.py [--setup-only] [argumentos do app]``
"""

import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VENV = RAIZ / ".venv"
PY_VENV = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
CARIMBO = VENV / ".instalado"
ENTRADAS = (RAIZ / "pyproject.toml", RAIZ / "requirements.txt")
MIN_PYTHON = (3, 11)
# Bibliotecas de sistema que o Qt (PySide6) e o OpenCV carregam em Debian/Ubuntu. Instalações
# desktop já trazem a maioria; contêineres, WSL e servidores não. Manter igual ao README.
PACOTES_APT = (
    "libgl1 libegl1 libx11-6 libx11-xcb1 libdbus-1-3 libfontconfig1 libfreetype6 libglib2.0-0 "
    "libxcb1 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-randr0 "
    "libxcb-render-util0 libxcb-render0 libxcb-shape0 libxcb-shm0 libxcb-sync1 libxcb-util1 "
    "libxcb-xfixes0 libxcb-xkb1 libxkbcommon0 libxkbcommon-x11-0"
)


def _assinatura() -> str:
    """Hash do conteúdo dos arquivos que definem as dependências."""
    h = hashlib.sha256()
    for arq in ENTRADAS:
        h.update(arq.read_bytes())
    return h.hexdigest()


def _tem_pip() -> bool:
    """Confere se o venv existente tem pip (um venv que falhou no meio fica sem ele)."""
    return subprocess.run([str(PY_VENV), "-m", "pip", "--version"], capture_output=True).returncode == 0


def _criar_venv() -> None:
    """Cria o ``.venv`` do zero; apaga o resultado parcial e orienta o usuário se falhar.

    Raises:
        SystemExit: Se o módulo ``venv``/``ensurepip`` não estiver disponível (comum em
            Debian/Ubuntu, onde ele vem no pacote ``python3-venv``).
    """
    print("Criando ambiente virtual em .venv ...", flush=True)
    shutil.rmtree(VENV, ignore_errors=True)
    # subprocess: o Debian/Ubuntu sem python3-venv encerra o processo (SystemExit) em vez de levantar erro
    if subprocess.run([sys.executable, "-m", "venv", str(VENV)]).returncode != 0:
        shutil.rmtree(VENV, ignore_errors=True)
        sys.exit(
            "Não foi possível criar o ambiente virtual.\n"
            "Em Debian/Ubuntu instale o suporte a venv e rode de novo:\n"
            "    sudo apt install python3-venv"
        )


def preparar() -> None:
    """Cria o venv e instala as dependências, se necessário.

    Raises:
        SystemExit: Se o Python for mais antigo que o mínimo suportado ou a instalação falhar.
    """
    if sys.version_info < MIN_PYTHON:
        sys.exit(f"Python {MIN_PYTHON[0]}.{MIN_PYTHON[1]}+ é necessário (encontrado {sys.version.split()[0]}).")
    if not PY_VENV.exists() or not _tem_pip():
        _criar_venv()
    assinatura = _assinatura()
    if CARIMBO.exists() and CARIMBO.read_text() == assinatura:
        return
    print("Instalando dependências (pode demorar na primeira vez) ...", flush=True)
    subprocess.run([str(PY_VENV), "-m", "pip", "install", "-q", "-r", "requirements.txt"], cwd=RAIZ, check=True)
    CARIMBO.write_text(assinatura)


def _diagnosticar() -> None:
    """Depois de uma falha do app, avisa se faltam bibliotecas de sistema do Qt/OpenCV (Linux)."""
    teste = subprocess.run(
        [str(PY_VENV), "-c", "import cv2; from PySide6 import QtWidgets"], capture_output=True, text=True
    )
    if teste.returncode != 0 and "cannot open shared object file" in teste.stderr:
        ultima = teste.stderr.strip().splitlines()[-1]
        print(
            f"\nFaltam bibliotecas do sistema ({ultima}).\n"
            f"Em Debian/Ubuntu instale e rode de novo:\n    sudo apt install {PACOTES_APT}",
            file=sys.stderr,
        )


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
    codigo = subprocess.call([str(PY_VENV), "-m", "pdi", *args], cwd=RAIZ)
    if codigo != 0:
        _diagnosticar()
    return codigo


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
