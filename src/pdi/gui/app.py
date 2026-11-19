"""Inicialização do aplicativo: registra as operações, aplica o tema e abre a janela."""

import importlib
import os
import pkgutil
import sys
from pathlib import Path

import pdi.ops


# No executável (PyInstaller) os módulos ficam dentro do pacote e ``pkgutil`` não os lista;
# ``tests/test_gui.py`` confere que esta lista é igual aos arquivos de ``ops/``.
MODULOS_OPS = ("color", "frequency", "intensity", "noise", "restoration", "spatial")


def load_operations() -> None:
    """Importa todos os módulos de ``pdi.ops`` (o import registra as operações no ``registry``)."""
    if getattr(sys, "frozen", False):
        nomes = MODULOS_OPS
    else:
        nomes = [m.name for m in pkgutil.iter_modules(pdi.ops.__path__)]
    for nome in nomes:
        importlib.import_module(f"pdi.ops.{nome}")


def run(argv: list[str]) -> int:
    """Abre a janela.

    Args:
        argv: Argumentos da linha de comando (sem o nome do programa). Caminhos ``.png`` são
            abertos em abas. ``--smoke-test`` monta a janela sem exibi-la, roda um processo e
            sai (usado no CI, que não tem tela).

    Returns:
        Código de saída do Qt.
    """
    smoke = "--smoke-test" in argv
    if smoke:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

    # Aviso inofensivo do Qt no Wayland ao trocar o foco de campos de texto; só polui o terminal.
    regras = os.environ.get("QT_LOGGING_RULES", "")
    os.environ["QT_LOGGING_RULES"] = ";".join(filter(None, [regras, "qt.qpa.wayland.textinput=false"]))

    from PySide6.QtWidgets import QApplication

    from pdi.gui import theme
    from pdi.gui.main_window import APP_NAME, MainWindow

    load_operations()
    app = QApplication.instance() or QApplication([sys.argv[0], *[a for a in argv if a.startswith("-")]])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    theme.apply_font(app)
    app.setStyleSheet(theme.STYLESHEET)

    win = MainWindow()
    arquivos = [Path(a) for a in argv if not a.startswith("-")]
    if arquivos:
        win.open_files(arquivos)

    if smoke:
        return _smoke(win)
    win.show()
    return app.exec()


def _smoke(win) -> int:
    """Abre a imagem de exemplo, roda a mediana e confere a prévia; 0 se tudo funcionou."""
    import cv2
    import numpy

    from pdi.gui.welcome import SAMPLES

    amostras = sorted(SAMPLES.glob("*.png"))
    if amostras:
        win.open_files(amostras[:1])
        win.op_list.select("median")
        ok = win.wait_idle() and win.current_tab() is not None and win.current_tab().result is not None
    else:
        ok = True
    print(f"PDI OK: numpy {numpy.__version__} | opencv {cv2.__version__} | {len(win.ops)} processos"
          + ("" if ok else " | FALHA na prévia"))
    win.close()
    return 0 if ok else 1
