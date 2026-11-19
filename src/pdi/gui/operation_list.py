"""Barra lateral esquerda: lista de processos agrupados por categoria, com busca."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QLabel, QLineEdit, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from pdi.core.types import Operation

_ROLE_OP = Qt.ItemDataRole.UserRole
_TIPOS = {"gray": "cinza", "rgb": "RGB"}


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
        self.setObjectName("LeftBar")
        self._ops = ops
        self._kind: str | None = None

        titulo = QLabel("PROCESSOS")
        titulo.setObjectName("SideTitle")
        self._busca = QLineEdit()
        self._busca.setPlaceholderText("Buscar processo…")
        self._busca.setClearButtonEnabled(True)
        self._busca.textChanged.connect(self._filtrar)

        self._tree = QTreeWidget()
        self._tree.setHeaderHidden(True)
        self._tree.setIndentation(12)
        self._tree.setRootIsDecorated(True)
        self._tree.setAnimated(True)
        self._tree.currentItemChanged.connect(self._ao_mudar)

        self._items: dict[str, QTreeWidgetItem] = {}
        grupos: dict[str, QTreeWidgetItem] = {}
        for op in ops:
            grupo = grupos.get(op.category)
            if grupo is None:
                grupo = QTreeWidgetItem(self._tree, [op.category])
                grupo.setFlags(Qt.ItemFlag.ItemIsEnabled)
                f = grupo.font(0)
                f.setBold(True)
                grupo.setFont(0, f)
                grupos[op.category] = grupo
            item = QTreeWidgetItem(grupo, [op.name])
            item.setData(0, _ROLE_OP, op.id)
            self._items[op.id] = item
        self._grupos = grupos
        self._tree.expandAll()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(titulo)
        busca_box = QWidget()
        bl = QVBoxLayout(busca_box)
        bl.setContentsMargins(10, 2, 10, 8)
        bl.addWidget(self._busca)
        lay.addWidget(busca_box)
        lay.addWidget(self._tree, 1)
        self.set_image_kind(None)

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
                filho.setHidden(not mostra)
                visiveis += mostra
            grupo.setHidden(visiveis == 0)
