"""Ponto de entrada (``python -m pdi``). Por ora só verifica as dependências; a janela virá da GUI."""

import numpy, cv2
print("PDI OK: numpy", numpy.__version__, "| opencv", cv2.__version__)