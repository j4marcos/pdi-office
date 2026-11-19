"""Barra lateral esquerda: lista de processos agrupados por categoria, com busca."""

from PySide6.QtCore import QRect, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QPainter
from PySide6.QtWidgets import QFrame, QHBoxLayout, QStyledItemDelegate, QLabel, QLineEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from pdi.core.types import Operation
from pdi.gui import icons, theme

_ROLE_OP = Qt.ItemDataRole.UserRole
_TIPOS = {"gray": "cinza", "rgb": "RGB"}


class _GrupoDelegate(QStyledItemDelegate):
    """Desenha, à direita de cada grupo, uma seta (aberto ⌄ / fechado ›) e, se fechado, quantos processos ele tem."""

    def __init__(self, tree: QTreeWidget) -> None:
        super().__init__(tree)
        self._tree = tree

    def paint(self, painter: QPainter, option, index) -> None:
        super().paint(painter, option, index)
        if index.parent().isValid():
            return
        aberto = self._tree.isExpanded(index)
        r = option.rect
        seta = icons.pixmap("chevron-down" if aberto else "chevron-right", theme.FG_MUTED, 14)
        painter.drawPixmap(r.right() - 22, r.center().y() - 7, seta)
        if not aberto:
            n = self._tree.model().rowCount(index)
            painter.save()
            f = painter.font()
            f.setPixelSize(11)
            painter.setFont(f)
            painter.setPen(QColor(theme.FG_DIM))
            painter.drawText(QRect(r.right() - 64, r.top(), 36, r.height()),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, str(n))
            painter.restore()


class OperationList(QWidget):
    """Árvore categoria → processo; desabilita os processos que não valem para a imagem aberta.

    Signals:
        operationSelected(object): ``Operation`` escolhida (ou ``None`` se a seleção sumiu).
    """

    operationSelected = Signal(object)

    def __init__(self, ops: list[Operation], parent=None) -> None:
        """Monta a lista.

        Args:
            ops: Operações registradas, na ordem de registro (a ordem das categorias segue a primeira
                aparição de cada uma).
            parent: Widget pai, opcional.
        """
        super().__init__(parent)
        self.setObjectName("Panel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._ops = ops
        self._kind: str | None = None

        titulo = QLabel("Processos")
        titulo.setObjectName("PanelTitle")
        self._contagem = QLabel(str(len(ops)))
        self._contagem.setObjectName("ChipMuted")
        topo = QHBoxLayout()
        topo.setContentsMargins(0, 0, 0, 0)
        topo.addWidget(titulo)
        topo.addStretch(1)
        topo.addWidget(self._contagem)

        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Buscar processo…")
        self._busca.setClearButtonEnabled(True)
        self._busca.addAction(icons.icon("search", theme.FG_MUTED, 14), QLineEdit.ActionPosition.LeadingPosition)
        self._busca.textChanged.connect(self._filtrar)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(18)  # os processos ficam alinhados depois do ícone do grupo
        self._tree.setRootIsDecorated(False)
        self._tree.setIconSize(QSize(15, 15))
        self._tree.setAnimated(True)
        self._tree.setVerticalScrollMode(QTreeWidget.ScrollMode.ScrollPerPixel)
        self._tree.setItemDelegate(_GrupoDelegate(self._tree))
        self._tree.currentItemChanged.connect(self._ao_mudar)
        self._tree.itemClicked.connect(self._clicou)

        self._items: dict[str, QTreeWidgetItem] = {}
        grupos: dict[str, QTreeWidgetItem] = {}
        for op in ops:
            grupo = grupos.get(op.category)
            if grupo is None:
                grupo = QTreeWidgetItem(self._tree, [op.category.upper()])
                grupo.setFlags(Qt.ItemFlag.ItemIsEnabled)
                grupo.setIcon(0, icons.icon(op.category, theme.FG_MUTED, 15))
                f = grupo.font(0)
                f.setWeight(f.Weight.DemiBold)
                f.setPixelSize(11)
                f.setLetterSpacing(f.SpacingType.AbsoluteSpacing, 0.6)
                grupo.setFont(0, f)
                grupo.setForeground(0, QBrush(QColor(theme.FG_MUTED)))
                grupo.setSizeHint(0, QSize(0, 34))
                grupos[op.category] = grupo
            item = QTreeWidgetItem(grupo, [op.name])
            item.setData(0, _ROLE_OP, op.id)
            item.setSizeHint(0, QSize(0, 30))
            self._items[op.id] = item
        self._grupos = grupos
        self._tree.expandAll()

        lay = QVBoxLayout(self)
        self._lay = lay
        lay.setContentsMargins(10, 12, 8, 8)
        lay.setSpacing(10)
        lay.addLayout(topo)
        lay.addWidget(self._busca)
        lay.addWidget(self._tree, 1)
        self.set_image_kind(None)

    def set_header(self, w: QWidget) -> None:
        """Coloca ``w`` no topo do painel, acima do título "Processos" (usado para a marca do app)."""
        divisor = QFrame()
        divisor.setObjectName("Divider")
        self._lay.insertWidget(0, w)
        self._lay.insertSpacing(1, 4)
        self._lay.insertWidget(2, divisor)
        self._lay.insertSpacing(3, 2)

    def _clicou(self, item: QTreeWidgetItem, _col: int) -> None:
        if item.parent() is None:  # clique no grupo recolhe ou expande
            item.setExpanded(not item.isExpanded())

    def _op(self, item: QTreeWidgetItem | None) -> Operation | None:
        if item is None:
            return None
        op_id = item.data(0, _ROLE_OP)
        return next((o for o in self._ops if o.id == op_id), None)

    def _ao_mudar(self, atual, _anterior) -> None:
        self.operationSelected.emit(self._op(atual))

    def current(self) -> Operation | None:
        """Operação selecionada (``None`` se for uma categoria ou nada)."""
        return self._op(self._tree.currentItem())

    def select(self, op_id: str) -> None:
        """Seleciona o processo pelo ``id``.

        Args:
            op_id: Identificador da operação.
        """
        item = self._items.get(op_id)
        if item is not None and not item.isDisabled():
            self._tree.setCurrentItem(item)

    def is_enabled(self, op_id: str) -> bool:
        """Diz se o processo está habilitado para a imagem atual.

        Args:
            op_id: Identificador da operação.

        Returns:
            ``True`` se o tipo da imagem da aba ativa está em ``supports``.
        """
        return not self._items[op_id].isDisabled()

    def set_image_kind(self, kind: str | None) -> None:
        """Habilita só os processos cujo ``supports`` contém o tipo da imagem aberta.

        Args:
            kind: ``"gray"``, ``"rgb"`` ou ``None`` (sem imagem: tudo habilitado para consulta).
        """
        self._kind = kind
        for op in self._ops:
            item = self._items[op.id]
            ok = kind is None or kind in op.supports
            item.setDisabled(not ok)
            tipos = " e ".join(_TIPOS[k] for k in ("gray", "rgb") if k in op.supports)
            item.setToolTip(0, f"{op.name}\nAceita imagens {tipos}" + ("" if ok else " (indisponível para esta imagem)"))
        n = len(self._ops) if kind is None else sum(kind in op.supports for op in self._ops)
        self._contagem.setText(f"{n}" if kind is None else f"{n} de {len(self._ops)}")
        atual = self._tree.currentItem()
        if atual is not None and atual.isDisabled():
            self._tree.setCurrentItem(None)

    def _filtrar(self, texto: str) -> None:
        texto = texto.strip().lower()
        for grupo in self._grupos.values():
            visiveis = 0
            for i in range(grupo.childCount()):
                filho = grupo.child(i)
                mostra = not texto or texto in filho.text(0).lower() or texto in grupo.text(0).lower()
                if mostra and texto:
                    grupo.setExpanded(True)
                filho.setHidden(not mostra)
                visiveis += mostra
            grupo.setHidden(visiveis == 0)
