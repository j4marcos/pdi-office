"""Aba de arquivo: imagem de trabalho à esquerda e prévia do processo à direita."""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSplitter, QStackedWidget, QTabBar, QVBoxLayout, QWidget

from pdi.core.types import Result
from pdi.core.utils import image_kind
from pdi.gui import icons, theme
from pdi.gui.image_view import ImageView


HEADER_H = 34


def _cabecalho(*widgets: QWidget) -> QWidget:
    """Faixa de altura fixa acima de cada painel (mesma altura nos dois, para as imagens alinharem)."""
    w = QWidget()
    w.setFixedHeight(HEADER_H)
    lay = QHBoxLayout(w)
    lay.setContentsMargins(4, 0, 0, 0)
    lay.setSpacing(8)
    for x in widgets:
        lay.addWidget(x, 0, Qt.AlignmentFlag.AlignVCenter)
    lay.addStretch(1)
    return w


def _cartao(*widgets: QWidget) -> QFrame:
    """Cartão arredondado (fundo da área da imagem) que envolve o visualizador."""
    f = QFrame()
    f.setObjectName("Pane")
    lay = QVBoxLayout(f)
    lay.setContentsMargins(1, 1, 1, 1)
    for x in widgets:
        lay.addWidget(x)
    return f


def _chip(texto: str, nome: str = "ChipMuted") -> QLabel:
    c = QLabel(texto)
    c.setObjectName(nome)
    return c


def _estado_vazio() -> tuple[QWidget, QLabel]:
    """Mensagem centralizada com ícone, mostrada quando não há prévia."""
    w = QWidget()
    ic = QLabel()
    ic.setPixmap(icons.pixmap("image", theme.FG_DIM, 40, stroke=1.5))
    ic.setAlignment(Qt.AlignmentFlag.AlignCenter)
    txt = QLabel()
    txt.setObjectName("EmptyState")
    txt.setAlignment(Qt.AlignmentFlag.AlignCenter)
    txt.setWordWrap(True)
    txt.setMaximumWidth(320)
    lay = QVBoxLayout(w)
    lay.addStretch(1)
    lay.addWidget(ic)
    lay.addSpacing(6)
    lay.addWidget(txt, 0, Qt.AlignmentFlag.AlignHCenter)
    lay.addStretch(1)
    return w, txt


@dataclass
class Step:
    """Processo aplicado na aba: descrição e imagem resultante."""

    label: str
    image: np.ndarray


class ImageTab(QWidget):
    """Documento aberto: arquivo, histórico de processos aplicados e prévia lado a lado.

    A imagem "de trabalho" é a original do arquivo depois dos processos aplicados; a prévia
    mostra o processo selecionado rodando sobre ela. Os dois painéis têm zoom sincronizado.

    Signals:
        zoomChanged(float): Zoom do painel principal.
        pixelHovered(str): Texto do pixel sob o cursor (vazio fora da imagem).
        previewSelectionChanged(): O usuário trocou a imagem exibida na prévia.
    """

    zoomChanged = Signal(float)
    pixelHovered = Signal(str)
    previewSelectionChanged = Signal()

    def __init__(self, path: Path, img: np.ndarray, warnings: list[str] | None = None, parent=None) -> None:
        """Cria a aba.

        Args:
            path: Arquivo de origem.
            img: Imagem carregada (``uint8`` cinza ou RGB).
            warnings: Avisos da leitura (conversões feitas em ``load_image``).
            parent: Widget pai, opcional.
        """
        super().__init__(parent)
        self.path = Path(path)
        self.original = img
        self.warnings = warnings or []
        self.steps: list[Step] = []
        self.result: Result | None = None
        self.result_op_id: str | None = None   # operação que gerou ``result``
        self.result_params: dict | None = None
        self.file_size = self.path.stat().st_size if self.path.exists() else 0

        self._hdr_esq = _chip("Original", "PaneHeader")
        self._chip_esq = _chip("")
        self.left = ImageView()

        self._hdr_dir = _chip("Prévia", "PaneHeader")
        self._chip_dir = _chip("", "Chip")
        self._chip_dir.hide()
        self._abas_res = QTabBar()
        self._abas_res.setObjectName("ResultTabs")
        self._abas_res.setDrawBase(False)
        self._abas_res.setExpanding(False)
        self._abas_res.setElideMode(Qt.TextElideMode.ElideNone)
        self._abas_res.setUsesScrollButtons(True)
        self._abas_res.currentChanged.connect(self._mostrar_resultado)
        self.right = ImageView()
        self._plot = None  # PlotView, criado na primeira vez (Matplotlib demora a importar)
        self._pilha = QStackedWidget()
        self._pilha.addWidget(self.right)
        self._vazio, self._vazio_txt = _estado_vazio()
        self._pilha.addWidget(self._vazio)
        self._pilha.setCurrentWidget(self._vazio)

        self.left.link(self.right)
        for v in (self.left, self.right):
            v.zoomChanged.connect(self.zoomChanged)
            v.pixelHovered.connect(lambda x, y, t: self.pixelHovered.emit(f"({x}, {y})  {t}" if t else ""))

        esq = QWidget()
        el = QVBoxLayout(esq)
        el.setContentsMargins(0, 0, 0, 0)
        el.setSpacing(0)
        el.addWidget(_cabecalho(self._hdr_esq, self._chip_esq))
        el.addWidget(_cartao(self.left), 1)
        dir_ = QWidget()
        dl = QVBoxLayout(dir_)
        dl.setContentsMargins(0, 0, 0, 0)
        dl.setSpacing(0)
        dl.addWidget(_cabecalho(self._hdr_dir, self._chip_dir))
        dl.addWidget(_cartao(self._pilha), 1)
        split = QSplitter(Qt.Orientation.Horizontal)
        split.setObjectName("PaneSplit")
        split.addWidget(esq)
        split.addWidget(dir_)
        split.setChildrenCollapsible(False)
        split.setStretchFactor(0, 1)
        split.setStretchFactor(1, 1)
        self._split = split
        self._dividido = False

        # saídas do processo: faixa de largura total, logo abaixo das abas de arquivo
        self._faixa_res = QWidget()
        self._faixa_res.setObjectName("OutputBar")
        self._faixa_res.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        fl = QHBoxLayout(self._faixa_res)
        fl.setContentsMargins(10, 0, 10, 0)
        fl.setSpacing(10)
        rotulo = QLabel("SAÍDAS")
        rotulo.setObjectName("SectionTitle")
        fl.addWidget(rotulo, 0, Qt.AlignmentFlag.AlignVCenter)
        fl.addWidget(self._abas_res, 1, Qt.AlignmentFlag.AlignBottom)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self._faixa_res)
        corpo = QVBoxLayout()
        corpo.setContentsMargins(10, 0, 10, 10)
        corpo.addWidget(split)
        lay.addLayout(corpo, 1)

        self._faixa_res.hide()
        self._atualizar_esquerda()

    def showEvent(self, ev) -> None:  # noqa: N802 (nome do Qt)
        super().showEvent(ev)
        if not self._dividido:  # na primeira exibição, metade para cada painel
            self._dividido = True
            meio = max(self._split.width() // 2, 1)
            self._split.setSizes([meio, meio])
            self.left.fit()

    # --- imagem de trabalho --------------------------------------------------------------------
    @property
    def current(self) -> np.ndarray:
        """Imagem de trabalho: a original depois dos processos aplicados."""
        return self.steps[-1].image if self.steps else self.original

    @property
    def kind(self) -> str:
        """``"gray"`` ou ``"rgb"`` da imagem de trabalho (a decomposição RGB gera canais cinza)."""
        return image_kind(self.current)

    @property
    def modified(self) -> bool:
        """Há processos aplicados ainda não exportados."""
        return bool(self.steps)

    def title(self) -> str:
        """Texto da aba (nome do arquivo, com ``●`` se tiver processos aplicados)."""
        return ("● " if self.modified else "") + self.path.name

    def _atualizar_esquerda(self) -> None:
        n = len(self.steps)
        self._hdr_esq.setText("Original" if not n else "Atual")
        self._chip_esq.setText(f"{n} processo{'s' if n > 1 else ''} aplicado{'s' if n > 1 else ''}")
        self._chip_esq.setVisible(bool(n))
        self.left.set_image(self.current)

    # --- prévia --------------------------------------------------------------------------------
    def set_busy(self, nome: str) -> None:
        """Indica que a prévia de ``nome`` está sendo calculada.

        Args:
            nome: Nome do processo em execução.
        """
        self._chip_dir.setText("processando…")
        self._chip_dir.show()

    def set_result(self, op_id: str, nome: str, params: dict, result: Result) -> None:
        """Mostra o resultado de um processo na prévia.

        Args:
            op_id: ``id`` da operação.
            nome: Nome da operação (cabeçalho do painel).
            params: Parâmetros usados.
            result: Saída da operação.
        """
        anterior = self._abas_res.tabText(self._abas_res.currentIndex()) if self._abas_res.count() else None
        self.result, self.result_op_id, self.result_params = result, op_id, dict(params)
        self._chip_dir.hide()
        self._hdr_dir.setToolTip(nome)
        self._abas_res.blockSignals(True)
        while self._abas_res.count():
            self._abas_res.removeTab(0)
        for titulo, _ in result.images:
            self._abas_res.addTab(titulo)
        for titulo, _ in result.plots:
            self._abas_res.addTab(titulo)
        self._abas_res.blockSignals(False)
        alvo = 0
        for i in range(self._abas_res.count()):  # mantém a mesma saída ao mexer nos parâmetros
            if self._abas_res.tabText(i) == anterior:
                alvo = i
        self._faixa_res.setVisible(self._abas_res.count() > 1)
        self._abas_res.setCurrentIndex(alvo)
        self._mostrar_resultado(alvo)

    def clear_result(self, mensagem: str | None = None) -> None:
        """Remove a prévia (por exemplo, ao trocar de processo ou depois de um erro).

        Args:
            mensagem: Texto opcional a exibir no lugar da prévia (o motivo da remoção).
        """
        self.result, self.result_op_id, self.result_params = None, None, None
        self._chip_dir.hide()
        self._faixa_res.hide()
        self._vazio_txt.setText(mensagem or "Escolha um processo na barra à esquerda para ver a prévia aqui.")
        self.right.set_image(None)
        self._pilha.setCurrentWidget(self._vazio)

    def _mostrar_resultado(self, i: int) -> None:
        if self.result is None or i < 0:
            return
        n_img = len(self.result.images)
        if i < n_img:
            self.right.set_image(self.result.images[i][1])
            self._pilha.setCurrentWidget(self.right)
            self.left.sync_partner()  # alinha zoom e posição da prévia com a esquerda
        else:
            if self._plot is None:
                from pdi.gui.plot_view import PlotView

                self._plot = PlotView()
                self._pilha.addWidget(self._plot)
            titulo, plot = self.result.plots[i - n_img]
            self._plot.show_plot(titulo, plot)
            self._pilha.setCurrentWidget(self._plot)
        self.previewSelectionChanged.emit()

    def preview_image(self) -> tuple[str, np.ndarray] | None:
        """Saída exibida na prévia (título, imagem); com um gráfico aberto, a primeira imagem do resultado.

        Returns:
            ``None`` se não há prévia ou o resultado não tem imagens.
        """
        if self.result is None or not self.result.images:
            return None
        i = self._abas_res.currentIndex()
        return self.result.images[i if 0 <= i < len(self.result.images) else 0]

    # --- histórico -----------------------------------------------------------------------------
    def apply(self, label: str) -> bool:
        """Torna a saída exibida na prévia a nova imagem de trabalho.

        Args:
            label: Descrição do passo (processo e parâmetros).

        Returns:
            ``False`` se não havia imagem na prévia.
        """
        saida = self.preview_image()
        if saida is None:
            return False
        titulo, img = saida
        if self.result is not None and len(self.result.images) > 1:
            label = f"{label} → {titulo}"
        self.steps.append(Step(label, img))
        self.clear_result()
        self._atualizar_esquerda()
        return True

    def undo(self) -> bool:
        """Desfaz o último processo aplicado; ``False`` se não havia nenhum."""
        if not self.steps:
            return False
        self.steps.pop()
        self.clear_result()
        self._atualizar_esquerda()
        return True

    def reset(self) -> None:
        """Descarta todos os processos aplicados."""
        self.steps.clear()
        self.clear_result()
        self._atualizar_esquerda()

    def zoom(self) -> float:
        """Zoom do painel da esquerda."""
        return self.left.zoom()
