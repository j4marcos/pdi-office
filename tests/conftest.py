"""Configuração comum: uma ``QApplication`` sem tela (``offscreen``) para todos os testes com Qt.

Precisa ser ``QApplication`` (e não ``QCoreApplication``) desde o início: o Qt só permite uma
instância por processo e os testes da interface criam widgets.
"""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


@pytest.fixture(scope="session")
def app():
    from PySide6.QtWidgets import QApplication

    return QApplication.instance() or QApplication([])
