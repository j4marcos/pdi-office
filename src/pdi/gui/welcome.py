"""Aba nova: botão para buscar arquivos e área para soltar PNGs arrastados."""

import sys
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

# Empacotado (PyInstaller), as amostras vão em ``<pasta do executável>/samples`` (--add-data).
_RAIZ = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[3]
SAMPLES = _RAIZ / "samples"


class WelcomePage(QWidget):
    """Página inicial de uma aba vazia.

    Signals:
        openRequested(): Clique em "Abrir arquivos…".
        samplesRequested(list): Clique em "Abrir exemplo" (lista de caminhos em ``samples/``).
    """

    openRequested = Signal()
    samplesRequested = Signal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Welcome")

        titulo = QLabel("PDI Office")
        titulo.setObjectName("WelcomeTitle")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("Processamento digital de imagens · PNG cinza 8 bits ou RGB 24 bits")
        sub.setObjectName("Muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.drop = QFrame()
        self.drop.setObjectName("DropZone")
        self.drop.setMinimumSize(420, 220)
        abrir = QPushButton("Abrir arquivos…")
        abrir.setObjectName("Primary")
        abrir.setCursor(Qt.CursorShape.PointingHandCursor)
        abrir.clicked.connect(self.openRequested)
        dica = QLabel("ou arraste arquivos .png para cá\nCada arquivo abre em uma aba")
        dica.setObjectName("Muted")
        dica.setAlignment(Qt.AlignmentFlag.AlignCenter)
        dl = QVBoxLayout(self.drop)
        dl.addStretch(1)
        linha = QHBoxLayout()
        linha.addStretch(1)
        linha.addWidget(abrir)
        linha.addStretch(1)
        dl.addLayout(linha)
        dl.addSpacing(10)
        dl.addWidget(dica)
        dl.addStretch(1)

        self._exemplos = sorted(SAMPLES.glob("*.png")) if SAMPLES.is_dir() else []
        exemplo = QPushButton("Abrir imagem de exemplo")
        exemplo.setFlat(True)
        exemplo.setObjectName("Muted")
        exemplo.setCursor(Qt.CursorShape.PointingHandCursor)
        exemplo.clicked.connect(lambda: self.samplesRequested.emit(list(self._exemplos)))
        exemplo.setVisible(bool(self._exemplos))

        atalhos = QLabel(
            "Ctrl+O abrir · Ctrl+S exportar · Ctrl+Enter aplicar · Ctrl+Z desfazer · "
            "Ctrl+W fechar aba · roda do mouse: zoom · duplo clique: ajustar"
        )
        atalhos.setObjectName("Muted")
        atalhos.setAlignment(Qt.AlignmentFlag.AlignCenter)
        atalhos.setWordWrap(True)

        centro = QWidget()
        centro.setMaximumWidth(620)
        cl = QVBoxLayout(centro)
        cl.addWidget(titulo)
        cl.addWidget(sub)
        cl.addSpacing(18)
        cl.addWidget(self.drop)
        cl.addWidget(exemplo, 0, Qt.AlignmentFlag.AlignHCenter)
        cl.addSpacing(12)
        cl.addWidget(atalhos)

        lay = QHBoxLayout(self)
        lay.addStretch(1)
        col = QVBoxLayout()
        col.addStretch(1)
        col.addWidget(centro)
        col.addStretch(2)
        lay.addLayout(col)
        lay.addStretch(1)

    def set_drag_active(self, ativo: bool) -> None:
        """Destaca a área de soltar enquanto há arquivos sendo arrastados sobre a janela.

        Args:
            ativo: ``True`` enquanto o arraste está sobre a janela.
        """
        self.drop.setProperty("active", "true" if ativo else "false")
        self.drop.style().unpolish(self.drop)
        self.drop.style().polish(self.drop)
