"""Aba nova: botão para buscar arquivos e área para soltar PNGs arrastados."""

import sys
from pathlib import Path

from PySide6.QtCore import QSize, Qt, Signal
from PySide6.QtWidgets import QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from pdi.gui import icons, theme

# Empacotado (PyInstaller), as amostras vão em ``<pasta do executável>/samples`` (--add-data).
_RAIZ = Path(sys._MEIPASS) if getattr(sys, "frozen", False) else Path(__file__).resolve().parents[3]
SAMPLES = _RAIZ / "samples"

ATALHOS = [
    ("Ctrl O", "Abrir arquivos"),
    ("Ctrl S", "Exportar PNG"),
    ("Ctrl Enter", "Aplicar processo"),
    ("Ctrl Z", "Desfazer"),
    ("Ctrl B", "Mostrar/ocultar processos"),
    ("Ctrl 0", "Ajustar à janela"),
]


def _kbd(texto: str) -> QWidget:
    w = QWidget()
    lay = QHBoxLayout(w)
    lay.setContentsMargins(0, 0, 0, 0)
    lay.setSpacing(3)
    for tecla in texto.split():
        k = QLabel(tecla)
        k.setObjectName("Kbd")
        lay.addWidget(k)
    lay.addStretch(1)
    return w


class WelcomePage(QWidget):
    """Página inicial de uma aba vazia.

    Signals:
        openRequested(): Clique em "Abrir arquivos…".
        samplesRequested(list): Clique em "Abrir imagem de exemplo" (caminhos em ``samples/``).
    """

    openRequested = Signal()
    samplesRequested = Signal(list)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("Welcome")

        titulo = QLabel("Abra uma imagem")
        titulo.setObjectName("WelcomeTitle")
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sub = QLabel("PNG em cinza 8 bits ou RGB 24 bits. Cada arquivo abre em uma aba.")
        sub.setObjectName("Muted")
        sub.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.drop = QFrame()
        self.drop.setObjectName("DropZone")
        self.drop.setMinimumSize(460, 240)
        caixa = QLabel()
        caixa.setObjectName("DropIcon")
        caixa.setFixedSize(56, 56)
        caixa.setAlignment(Qt.AlignmentFlag.AlignCenter)
        caixa.setPixmap(icons.pixmap("upload", theme.ACCENT_TEXT, 26))
        arraste = QLabel("Arraste arquivos .png para cá")
        arraste.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ou = QLabel("ou")
        ou.setObjectName("Muted")
        ou.setAlignment(Qt.AlignmentFlag.AlignCenter)
        abrir = QPushButton(" Abrir arquivos…")
        abrir.setObjectName("Primary")
        abrir.setIcon(icons.icon("folder", "#ffffff", 16))
        abrir.setIconSize(QSize(16, 16))
        abrir.setCursor(Qt.CursorShape.PointingHandCursor)
        abrir.setMinimumWidth(180)
        abrir.clicked.connect(self.openRequested)
        dl = QVBoxLayout(self.drop)
        dl.setSpacing(8)
        dl.addStretch(1)
        dl.addWidget(caixa, 0, Qt.AlignmentFlag.AlignHCenter)
        dl.addSpacing(6)
        dl.addWidget(arraste)
        dl.addWidget(ou)
        dl.addWidget(abrir, 0, Qt.AlignmentFlag.AlignHCenter)
        dl.addStretch(1)

        self._exemplos = sorted(SAMPLES.glob("*.png")) if SAMPLES.is_dir() else []
        exemplo = QPushButton(" Abrir imagem de exemplo")
        exemplo.setObjectName("Ghost")
        exemplo.setIcon(icons.icon("image", theme.FG_MUTED, 15, active=theme.FG))
        exemplo.setCursor(Qt.CursorShape.PointingHandCursor)
        exemplo.clicked.connect(lambda: self.samplesRequested.emit(list(self._exemplos)))
        exemplo.setVisible(bool(self._exemplos))

        grade = QGridLayout()
        grade.setHorizontalSpacing(14)
        grade.setVerticalSpacing(8)
        for i, (teclas, desc) in enumerate(ATALHOS):
            linha, col = divmod(i, 2)
            d = QLabel(desc)
            d.setObjectName("Muted")
            grade.addWidget(d, linha, col * 2)
            grade.addWidget(_kbd(teclas), linha, col * 2 + 1)
        dica = QLabel("Roda do mouse aproxima · arrastar move · duplo clique ajusta")
        dica.setObjectName("Muted")
        dica.setAlignment(Qt.AlignmentFlag.AlignCenter)

        centro = QWidget()
        centro.setMaximumWidth(560)
        cl = QVBoxLayout(centro)
        cl.setSpacing(6)
        cl.addWidget(titulo)
        cl.addWidget(sub)
        cl.addSpacing(18)
        cl.addWidget(self.drop)
        cl.addSpacing(4)
        cl.addWidget(exemplo, 0, Qt.AlignmentFlag.AlignHCenter)
        cl.addSpacing(18)
        atalhos = QWidget()
        atalhos.setLayout(grade)
        cl.addWidget(atalhos, 0, Qt.AlignmentFlag.AlignHCenter)
        cl.addSpacing(6)
        cl.addWidget(dica)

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
