"""Visualizador de imagem com zoom (roda do mouse), arrasto e sincronização entre dois painéis."""

import numpy as np
from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QImage, QPainter, QPixmap, QTransform
from PySide6.QtWidgets import QGraphicsPixmapItem, QGraphicsScene, QGraphicsView

ZOOM_MIN, ZOOM_MAX, ZOOM_PASSO = 0.02, 64.0, 1.25
GRADE = 18                          # espaçamento dos pontos do fundo, em pixels de tela
COR_PONTO = QColor(255, 255, 255, 16)


def to_qimage(img: np.ndarray) -> QImage:
    """Converte uma imagem ``uint8`` cinza (H, W) ou RGB (H, W, 3) em ``QImage``.

    Args:
        img: Imagem ``uint8``.

    Returns:
        Cópia independente do array (o ``QImage`` não aponta para a memória do NumPy).

    Raises:
        ValueError: Se o shape não for cinza nem RGB.
    """
    img = np.ascontiguousarray(img)
    h, w = img.shape[:2]
    if img.ndim == 2:
        fmt = QImage.Format.Format_Grayscale8
    elif img.ndim == 3 and img.shape[2] == 3:
        fmt = QImage.Format.Format_RGB888
    else:
        raise ValueError(f"Formato de imagem não suportado: {img.shape}")
    return QImage(img.data, w, h, img.strides[0], fmt).copy()


def pixel_text(img: np.ndarray, x: int, y: int) -> str:
    """Texto do valor do pixel (x, y) para a barra de status.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        x: Coluna do pixel.
        y: Linha do pixel.

    Returns:
        ``"128"`` em cinza ou ``"R 12  G 34  B 56"`` em RGB.
    """
    v = img[y, x]
    if img.ndim == 2:
        return str(int(v))
    return f"R {int(v[0])}  G {int(v[1])}  B {int(v[2])}"


class ImageView(QGraphicsView):
    """Mostra um ``ndarray``; roda do mouse aproxima, arrastar move, duplo clique ajusta à janela.

    Signals:
        zoomChanged(float): Novo fator de zoom (1.0 = 100%).
        pixelHovered(int, int, str): Coordenadas e valor do pixel sob o cursor; (-1, -1, "") fora da imagem.
    """

    zoomChanged = Signal(float)
    pixelHovered = Signal(int, int, str)

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._scene = QGraphicsScene(self)
        self._item = QGraphicsPixmapItem()
        self._item.setTransformationMode(Qt.TransformationMode.FastTransformation)  # pixels nítidos no zoom
        self._scene.addItem(self._item)
        self.setScene(self._scene)
        self._img: np.ndarray | None = None
        self._fit = True
        self._partner: "ImageView | None" = None
        self._syncing = False

        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
        self.setMouseTracking(True)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)  # fundo fixo na tela
        self.viewport().setAutoFillBackground(False)
        self.horizontalScrollBar().valueChanged.connect(self._push_scroll)
        self.verticalScrollBar().valueChanged.connect(self._push_scroll)

    # --- conteúdo -------------------------------------------------------------------------------
    def set_image(self, img: np.ndarray | None) -> None:
        """Troca a imagem exibida mantendo o zoom atual (ou reajusta, se estiver em modo "ajustar").

        Args:
            img: Imagem ``uint8`` cinza ou RGB, ou ``None`` para limpar.
        """
        mesmo_tamanho = img is not None and self._img is not None and img.shape[:2] == self._img.shape[:2]
        self._img = img
        if img is None:
            self._item.setPixmap(QPixmap())
            return
        self._item.setPixmap(QPixmap.fromImage(to_qimage(img)))
        self._scene.setSceneRect(self._item.boundingRect())
        if self._fit or not mesmo_tamanho:
            self.fit()

    def image(self) -> np.ndarray | None:
        """Imagem exibida no momento."""
        return self._img

    # --- zoom -----------------------------------------------------------------------------------
    def zoom(self) -> float:
        """Fator de zoom atual (1.0 = 100%)."""
        return self.transform().m11()

    def fit(self) -> None:
        """Ajusta a imagem inteira à área visível (sem passar de 100% em imagens pequenas)."""
        self._fit = True
        if self._img is None:
            return
        rect = self._item.boundingRect()
        vw, vh = max(self.viewport().width() - 2, 1), max(self.viewport().height() - 2, 1)
        z = min(vw / rect.width(), vh / rect.height(), 1.0)
        self._apply_zoom(z)
        self.centerOn(rect.center())

    def set_zoom(self, z: float) -> None:
        """Define o zoom absoluto (sai do modo "ajustar").

        Args:
            z: Fator de zoom (1.0 = tamanho real).
        """
        self._fit = False
        self._apply_zoom(z)

    def zoom_by(self, fator: float) -> None:
        """Multiplica o zoom atual por ``fator``.

        Args:
            fator: Multiplicador (maior que 1 aproxima, menor que 1 afasta).
        """
        self.set_zoom(self.zoom() * fator)

    def _apply_zoom(self, z: float) -> None:
        z = min(max(z, ZOOM_MIN), ZOOM_MAX)
        self.setTransform(QTransform.fromScale(z, z))
        self.zoomChanged.emit(z)
        self._push_view()

    # --- sincronização entre original e prévia --------------------------------------------------
    def link(self, other: "ImageView") -> None:
        """Sincroniza zoom e posição com outro visualizador (nos dois sentidos).

        Args:
            other: O outro ``ImageView`` a acompanhar.
        """
        self._partner, other._partner = other, self

    def sync_partner(self) -> None:
        """Copia zoom e posição deste painel para o painel ligado."""
        self._push_view()

    def _push_view(self) -> None:
        p = self._partner
        if p is None or self._syncing or p._img is None:
            return
        p._syncing = True
        p._fit = self._fit
        p.setTransform(self.transform())
        p.horizontalScrollBar().setValue(self.horizontalScrollBar().value())
        p.verticalScrollBar().setValue(self.verticalScrollBar().value())
        p.zoomChanged.emit(p.zoom())
        p._syncing = False

    def _push_scroll(self) -> None:
        p = self._partner
        if p is None or self._syncing or p._img is None:
            return
        p._syncing = True
        p.horizontalScrollBar().setValue(self.horizontalScrollBar().value())
        p.verticalScrollBar().setValue(self.verticalScrollBar().value())
        p._syncing = False

    def drawBackground(self, painter: QPainter, rect) -> None:  # noqa: N802 (nome do Qt)
        """Grade de pontos discreta, fixa na tela (não acompanha o zoom)."""
        painter.save()
        painter.resetTransform()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(COR_PONTO)
        r = self.viewport().rect()
        for x in range(GRADE // 2, r.width(), GRADE):
            for y in range(GRADE // 2, r.height(), GRADE):
                painter.drawEllipse(QPointF(x, y), 1.0, 1.0)
        painter.restore()

    # --- eventos --------------------------------------------------------------------------------
    def wheelEvent(self, event) -> None:  # noqa: N802 (nome do Qt)
        if self._img is None:
            return
        passos = event.angleDelta().y() / 120
        if passos:
            self.zoom_by(ZOOM_PASSO ** passos)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        self.fit()
        self._push_view()

    def resizeEvent(self, event) -> None:  # noqa: N802
        super().resizeEvent(event)
        if self._fit:
            self.fit()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802
        super().mouseMoveEvent(event)
        if self._img is None:
            return
        p: QPointF = self.mapToScene(event.position().toPoint())
        x, y = int(p.x()), int(p.y())
        h, w = self._img.shape[:2]
        if 0 <= x < w and 0 <= y < h:
            self.pixelHovered.emit(x, y, pixel_text(self._img, x, y))
        else:
            self.pixelHovered.emit(-1, -1, "")

    def leaveEvent(self, event) -> None:  # noqa: N802
        super().leaveEvent(event)
        self.pixelHovered.emit(-1, -1, "")
