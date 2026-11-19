"""Barra lateral direita: parâmetros do processo (gerados a partir dos ``Param``) e ações."""

import math

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from pdi.core.types import Operation, Param

_TIPOS = {"gray": "cinza", "rgb": "RGB"}


class ParamControl(QWidget):
    """Controle de um ``Param``: slider + campo numérico (int/float), caixa (bool) ou lista (choice).

    Signals:
        changed(): O valor mudou.
    """

    changed = Signal()

    def __init__(self, param: Param, parent=None) -> None:
        super().__init__(parent)
        self.param = param
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(8)
        self._slider: QSlider | None = None
        self._spin: QSpinBox | QDoubleSpinBox | None = None
        self._check: QCheckBox | None = None
        self._combo: QComboBox | None = None

        if param.kind in ("int", "float"):
            lo = param.min if param.min is not None else 0
            hi = param.max if param.max is not None else 100
            passo = param.step or (1 if param.kind == "int" else 0.1)
            if param.kind == "int":
                passo = max(int(passo), 2 if param.odd_only else 1)
                spin = QSpinBox()
                spin.setRange(int(lo), int(hi))
                spin.setSingleStep(passo)
            else:
                spin = QDoubleSpinBox()
                casas = max(0, -math.floor(math.log10(passo))) if passo < 1 else 0
                spin.setDecimals(max(casas, 1) if casas else 1)
                spin.setRange(float(lo), float(hi))
                spin.setSingleStep(passo)
            spin.setKeyboardTracking(False)
            spin.setFixedWidth(74)
            self._lo, self._passo = lo, passo
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, max(1, round((hi - lo) / passo)))
            slider.valueChanged.connect(lambda i: self._spin.setValue(self._lo + i * self._passo))
            spin.valueChanged.connect(self._spin_mudou)
            self._slider, self._spin = slider, spin
            lay.addWidget(slider, 1)
            lay.addWidget(spin)
        elif param.kind == "bool":
            self._check = QCheckBox()
            self._check.toggled.connect(self.changed)
            lay.addWidget(self._check)
            lay.addStretch(1)
        elif param.kind == "choice":
            self._combo = QComboBox()
            self._combo.addItems([str(c) for c in (param.choices or [])])
            self._combo.currentIndexChanged.connect(self.changed)
            lay.addWidget(self._combo, 1)
        else:
            raise ValueError(f"Tipo de parâmetro desconhecido: {param.kind}")
        self.set_value(param.default)

    def _spin_mudou(self, v) -> None:
        if self.param.odd_only and int(v) % 2 == 0:  # digitado par: sobe para o ímpar seguinte
            self._spin.setValue(min(int(v) + 1, self._spin.maximum()))
            return
        self._slider.blockSignals(True)
        self._slider.setValue(round((v - self._lo) / self._passo))
        self._slider.blockSignals(False)
        self.changed.emit()

    def value(self):
        """Valor atual, no tipo que a função da operação espera."""
        if self._spin is not None:
            return int(self._spin.value()) if self.param.kind == "int" else float(self._spin.value())
        if self._check is not None:
            return self._check.isChecked()
        return self._combo.currentText()

    def set_value(self, v) -> None:
        """Define o valor (emite ``changed`` se mudar).

        Args:
            v: Novo valor, no tipo do parâmetro.
        """
        if self._spin is not None:
            self._spin.setValue(v)
            self._spin_mudou(self._spin.value())  # sincroniza o slider mesmo sem mudança
        elif self._check is not None:
            self._check.setChecked(bool(v))
        else:
            i = self._combo.findText(str(v))
            self._combo.setCurrentIndex(max(i, 0))


class ParamPanel(QWidget):
    """Parâmetros do processo atual, ações e informações do resultado.

    Signals:
        paramsChanged(): Algum parâmetro mudou (a janela decide se gera a prévia).
        previewRequested(): Pedido explícito de prévia (botão ou ativar a prévia automática).
        applyRequested(): Aplicar o processo à imagem da aba (o resultado vira a nova base).
        exportRequested(): Exportar a imagem exibida na prévia como ``.png``.
        undoRequested(): Desfazer o último processo aplicado.
        resetRequested(): Voltar para a imagem original do arquivo.
    """

    paramsChanged = Signal()
    previewRequested = Signal()
    applyRequested = Signal()
    exportRequested = Signal()
    undoRequested = Signal()
    resetRequested = Signal()

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("RightBar")
        self._op: Operation | None = None
        self._controles: list[ParamControl] = []
        self._memoria: dict[str, dict] = {}  # últimos valores usados em cada operação

        titulo = QLabel("PARÂMETROS")
        titulo.setObjectName("SideTitle")

        self._nome = QLabel("Nenhum processo selecionado")
        self._nome.setObjectName("OpTitle")
        self._nome.setWordWrap(True)
        self._detalhe = QLabel("Escolha um processo na lista à esquerda.")
        self._detalhe.setObjectName("Muted")
        self._detalhe.setWordWrap(True)

        self._form_box = QWidget()
        self._form = QFormLayout(self._form_box)
        self._form.setContentsMargins(0, 8, 0, 0)
        self._form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapAllRows)
        self._form.setVerticalSpacing(6)

        self._padrao = QPushButton("Restaurar padrões")
        self._padrao.setFlat(True)
        self._padrao.setObjectName("Muted")
        self._padrao.setCursor(Qt.CursorShape.PointingHandCursor)
        self._padrao.clicked.connect(self.reset_defaults)

        self._auto = QCheckBox("Prévia automática")
        self._auto.setChecked(True)
        self._auto.setToolTip("Recalcula a prévia sempre que um parâmetro muda")
        self._auto.toggled.connect(self._auto_mudou)
        self._btn_preview = QPushButton("Pré-visualizar")
        self._btn_preview.clicked.connect(self.previewRequested)

        self._btn_aplicar = QPushButton("Aplicar")
        self._btn_aplicar.setObjectName("Primary")
        self._btn_aplicar.setToolTip("Aplica o processo: a prévia vira a imagem de trabalho da aba (Ctrl+Enter)")
        self._btn_aplicar.clicked.connect(self.applyRequested)
        self._btn_exportar = QPushButton("Exportar PNG…")
        self._btn_exportar.setToolTip("Salva a imagem exibida na prévia em um novo arquivo (Ctrl+S)")
        self._btn_exportar.clicked.connect(self.exportRequested)
        self._btn_desfazer = QPushButton("Desfazer")
        self._btn_desfazer.setToolTip("Desfaz o último processo aplicado (Ctrl+Z)")
        self._btn_desfazer.clicked.connect(self.undoRequested)
        self._btn_original = QPushButton("Original")
        self._btn_original.setToolTip("Descarta todos os processos aplicados nesta aba")
        self._btn_original.clicked.connect(self.resetRequested)

        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setObjectName("Muted")

        acoes = QLabel("AÇÕES")
        acoes.setObjectName("SectionTitle")
        linha2 = QHBoxLayout()
        linha2.addWidget(self._btn_desfazer)
        linha2.addWidget(self._btn_original)

        info_t = QLabel("RESULTADO")
        info_t.setObjectName("SectionTitle")
        self._info = QLabel("—")
        self._info.setObjectName("Muted")
        self._info.setWordWrap(True)
        self._info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        hist_t = QLabel("HISTÓRICO DA ABA")
        hist_t.setObjectName("SectionTitle")
        self._hist = QLabel("—")
        self._hist.setObjectName("Muted")
        self._hist.setWordWrap(True)

        corpo = QWidget()
        cl = QVBoxLayout(corpo)
        cl.setContentsMargins(14, 4, 14, 14)
        cl.setSpacing(6)
        cl.addWidget(self._nome)
        cl.addWidget(self._detalhe)
        cl.addWidget(self._form_box)
        cl.addWidget(self._padrao, 0, Qt.AlignmentFlag.AlignLeft)
        cl.addSpacing(4)
        cl.addWidget(self._auto)
        cl.addWidget(self._btn_preview)
        cl.addWidget(acoes)
        cl.addWidget(self._btn_aplicar)
        cl.addWidget(self._btn_exportar)
        cl.addLayout(linha2)
        cl.addWidget(self._status)
        cl.addWidget(info_t)
        cl.addWidget(self._info)
        cl.addWidget(hist_t)
        cl.addWidget(self._hist)
        cl.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(corpo)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(titulo)
        lay.addWidget(scroll, 1)

        self._auto_mudou(True)
        self.set_operation(None)
        self.set_state(has_image=False, has_preview=False, can_undo=False)

    # --- operação ------------------------------------------------------------------------------
    def operation(self) -> Operation | None:
        """Operação exibida no painel."""
        return self._op

    def set_operation(self, op: Operation | None) -> None:
        """Recria os controles para ``op`` (lembrando os últimos valores usados nela).

        Args:
            op: Operação a exibir, ou ``None`` para limpar o painel.
        """
        if self._op is not None:
            self._memoria[self._op.id] = self.params()
        self._op = op
        while self._form.rowCount():
            self._form.removeRow(0)
        self._controles = []
        if op is None:
            self._nome.setText("Nenhum processo selecionado")
            self._detalhe.setText("Escolha um processo na lista à esquerda.")
            self._padrao.hide()
            return
        self._nome.setText(op.name)
        tipos = " e ".join(_TIPOS[k] for k in ("gray", "rgb") if k in op.supports)
        self._detalhe.setText(f"{op.category} · imagens {tipos}")
        lembrados = self._memoria.get(op.id, {})
        for p in op.params:
            c = ParamControl(p)
            if p.name in lembrados:
                c.set_value(lembrados[p.name])
            c.changed.connect(self.paramsChanged)
            self._form.addRow(p.label, c)
            self._controles.append(c)
        if not op.params:
            vazio = QLabel("Este processo não tem parâmetros.")
            vazio.setObjectName("Muted")
            self._form.addRow(vazio)
        self._padrao.setVisible(bool(op.params))

    def params(self) -> dict:
        """Parâmetros nomeados atuais, prontos para ``op.run(img, **params)``."""
        return {c.param.name: c.value() for c in self._controles}

    def reset_defaults(self) -> None:
        """Volta todos os parâmetros ao valor padrão."""
        for c in self._controles:
            c.blockSignals(True)
            c.set_value(c.param.default)
            c.blockSignals(False)
        self.paramsChanged.emit()

    def auto_preview(self) -> bool:
        """Se a prévia deve ser recalculada a cada mudança de parâmetro."""
        return self._auto.isChecked()

    def _auto_mudou(self, ligado: bool) -> None:
        self._btn_preview.setVisible(not ligado)
        if ligado:
            self.previewRequested.emit()

    # --- estado --------------------------------------------------------------------------------
    def set_state(self, *, has_image: bool, has_preview: bool, can_undo: bool) -> None:
        """Habilita as ações conforme a aba atual.

        Args:
            has_image: Há uma imagem aberta.
            has_preview: Há um resultado de prévia válido para o processo atual.
            can_undo: Há processos aplicados na aba.
        """
        tem_op = self._op is not None
        self._btn_preview.setEnabled(has_image and tem_op)
        self._btn_aplicar.setEnabled(has_preview)
        self._btn_exportar.setEnabled(has_image)
        self._btn_desfazer.setEnabled(can_undo)
        self._btn_original.setEnabled(can_undo)

    def set_status(self, texto: str, tipo: str = "Muted") -> None:
        """Mensagem curta abaixo das ações.

        Args:
            texto: Mensagem a exibir (vazio esconde).
            tipo: Estilo: ``"Muted"``, ``"Error"`` ou ``"Warning"``.
        """
        self._status.setObjectName(tipo)
        self._status.style().unpolish(self._status)  # reaplica o estilo após trocar o objectName
        self._status.style().polish(self._status)
        self._status.setText(texto)
        self._status.setVisible(bool(texto))

    def set_info(self, info: dict[str, str] | None) -> None:
        """Mostra as métricas de ``Result.info``.

        Args:
            info: Métricas em texto, ou ``None`` para limpar.
        """
        if not info:
            self._info.setText("—")
            return
        self._info.setText("<br>".join(f"<b>{k}</b>: {v}" for k, v in info.items()))

    def set_history(self, passos: list[str]) -> None:
        """Mostra os processos já aplicados na aba, em ordem.

        Args:
            passos: Descrições dos processos aplicados.
        """
        self._hist.setText("<br>".join(f"{i}. {p}" for i, p in enumerate(passos, 1)) if passos else "Imagem original")
