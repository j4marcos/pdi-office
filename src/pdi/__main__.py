"""Ponto de entrada (``python -m pdi [arquivos.png] [--smoke-test]``): abre a janela do aplicativo."""

import sys

from pdi.gui.app import run

if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
