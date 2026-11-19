"""Barra lateral direita: parâmetros do processo (gerados a partir dos ``Param``) e ações."""

import math

from PySide6.QtCore import QRectF, QSize, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QStyle,
    QStyleOptionSlider,
    QButtonGroup,
    QCheckBox,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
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
from pdi.gui import icons, theme

_TIPOS = {"gray": "Cinza", "rgb": "RGB"}


def _label(texto: str, nome: str) -> QLabel:
    lbl = QLabel(texto)
    lbl.setObjectName(nome)
    return lbl


def _divisor() -> QFrame:
    d = QFrame()
    d.setObjectName("Divider")
    return d


def _limpar(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.hide()  # deleteLater só age no próximo ciclo; esconder evita a sobreposição até lá
            w.deleteLater()
        elif item.layout() is not None:
            _limpar(item.layout())
            item.layout().deleteLater()


class ClickSlider(QSlider):
    """``QSlider`` que pula direto para o ponto clicado (e segue arrastando a partir dali)."""

    def mousePressEvent(self, event) -> None:  # noqa: N802 (nome do Qt)
        if event.button() == Qt.MouseButton.LeftButton:
            opt = QStyleOptionSlider()
            self.initStyleOption(opt)
            estilo = self.style()
            alca = estilo.subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderHandle, self)
            if not alca.contains(event.position().toPoint()):
                trilho = estilo.subControlRect(QStyle.ComplexControl.CC_Slider, opt, QStyle.SubControl.SC_SliderGroove, self)
                meio = alca.width() / 2
                x = event.position().x() - trilho.x() - meio
                largura = max(1, int(trilho.width() - alca.width()))
                self.setValue(QStyle.sliderValueFromPosition(self.minimum(), self.maximum(), int(x), largura,
                                                             opt.upsideDown))
        super().mousePressEvent(event)  # com a alça já sob o cursor, o Qt inicia o arrasto


class Switch(QCheckBox):
    """Interruptor (trilho arredondado com botão deslizante) no lugar da caixa de seleção."""

    W, H = 32, 18

    def sizeHint(self) -> QSize:  # noqa: N802 (nome do Qt)
        fm = self.fontMetrics()
        return QSize(self.W + 10 + fm.horizontalAdvance(self.text()), max(self.H, fm.height()) + 4)

    def hitButton(self, pos) -> bool:  # noqa: N802
        return self.rect().contains(pos)

    def paintEvent(self, _ev) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = (self.height() - self.H) / 2
        ligado = self.isChecked()
        p.setPen(Qt.PenStyle.NoPen if ligado else QPen(QColor(theme.BORDER_STRONG), 1))
        p.setBrush(QColor(theme.ACCENT if ligado else theme.BG_HOVER))
        if not self.isEnabled():
            p.setOpacity(0.4)
        p.drawRoundedRect(QRectF(0.5, y + 0.5, self.W - 1, self.H - 1), self.H / 2, self.H / 2)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#ffffff" if ligado else theme.FG_MUTED))
        r = self.H - 6
        x = self.W - r - 3 if ligado else 3
        p.drawEllipse(QRectF(x, y + 3, r, r))
        p.setPen(QColor(theme.FG))
        p.drawText(QRectF(self.W + 10, 0, self.width() - self.W - 10, self.height()),
                   Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self.text())
        p.end()


class ParamControl(QWidget):
    """Controle de um ``Param`` com o próprio rótulo.

    ``int``/``float``: rótulo e campo numérico na mesma linha, slider embaixo. ``bool``: interruptor.
    ``choice``: botões segmentados.

    Signals:
        changed(): O valor mudou.
    """

    changed = Signal()

    def __init__(self, param: Param, parent=None) -> None:
        super().__init__(parent)
        self.param = param
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)
        self._slider: QSlider | None = None
        self._spin: QSpinBox | QDoubleSpinBox | None = None
        self._check: QCheckBox | None = None
        self._grupo: QButtonGroup | None = None

        linha = QHBoxLayout()
        linha.setContentsMargins(0, 0, 0, 0)
        if param.kind != "bool":
            linha.addWidget(QLabel(param.label), 1)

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
                spin.setDecimals(max(casas, 1))
                spin.setRange(float(lo), float(hi))
                spin.setSingleStep(passo)
            spin.setKeyboardTracking(False)
            spin.setAlignment(Qt.AlignmentFlag.AlignRight)
            spin.setFixedWidth(70)
            if param.odd_only:
                spin.setToolTip("Somente valores ímpares")
            self._lo, self._passo = lo, passo
            slider = ClickSlider(Qt.Orientation.Horizontal)
            slider.setRange(0, max(1, round((hi - lo) / passo)))
            slider.valueChanged.connect(lambda i: self._spin.setValue(self._lo + i * self._passo))
            spin.valueChanged.connect(self._spin_mudou)
            self._slider, self._spin = slider, spin
            linha.addWidget(spin)
            lay.addLayout(linha)
            lay.addWidget(slider)
        elif param.kind == "bool":
            self._check = Switch(param.label)
            self._check.toggled.connect(self.changed)
            lay.addWidget(self._check)
        elif param.kind == "choice":
            lay.addLayout(linha)
            seg = QWidget()
            seg.setObjectName("Segmented")
            seg.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
            sl = QHBoxLayout(seg)
            sl.setContentsMargins(3, 3, 3, 3)
            sl.setSpacing(2)
            self._grupo = QButtonGroup(self)
            for c in param.choices or []:
                b = QPushButton(str(c))
                b.setCheckable(True)
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                self._grupo.addButton(b)
                sl.addWidget(b, 1)
            self._grupo.buttonToggled.connect(lambda _b, marcado: marcado and self.changed.emit())
            lay.addWidget(seg)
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
        b = self._grupo.checkedButton()
        return b.text() if b is not None else None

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
            botoes = self._grupo.buttons()
            alvo = next((b for b in botoes if b.text() == str(v)), botoes[0] if botoes else None)
            if alvo is not None:
                alvo.setChecked(True)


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
        self.setObjectName("Panel")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self._op: Operation | None = None
        self._controles: list[ParamControl] = []
        self._memoria: dict[str, dict] = {}  # últimos valores usados em cada operação
        self._info_dict: dict[str, str] = {}

        # --- cabeçalho do processo ---
        self._categoria = _label("", "Chip")
        self._tipos = _label("", "ChipMuted")
        self._chips = QWidget()
        chips = QHBoxLayout(self._chips)
        chips.setContentsMargins(0, 0, 0, 0)
        chips.setSpacing(6)
        chips.addWidget(self._categoria)
        chips.addWidget(self._tipos)
        chips.addStretch(1)
        self._nome = _label("Nenhum processo", "OpTitle")
        self._nome.setWordWrap(True)
        self._detalhe = _label("Escolha um processo na lista à esquerda para ajustar os parâmetros.", "Muted")
        self._detalhe.setWordWrap(True)

        # --- parâmetros ---
        self._form_box = QWidget()
        self._form = QVBoxLayout(self._form_box)
        self._form.setContentsMargins(0, 0, 0, 0)
        self._form.setSpacing(14)
        self._padrao = self._botao("Restaurar padrões", "reset", "Ghost", self.reset_defaults)

        # --- prévia e ações ---
        self._auto = Switch("Prévia automática")
        self._auto.setChecked(True)
        self._auto.setToolTip("Recalcula a prévia sempre que um parâmetro muda")
        self._auto.toggled.connect(self._auto_mudou)
        self._btn_preview = self._botao("Pré-visualizar", "play", None, self.previewRequested.emit)
        self._btn_aplicar = self._botao("Aplicar", "check", "Primary", self.applyRequested.emit, cor="#ffffff")
        self._btn_aplicar.setToolTip("A prévia vira a imagem de trabalho da aba (Ctrl+Enter)")
        self._btn_exportar = self._botao("Exportar PNG", "download", None, self.exportRequested.emit)
        self._btn_exportar.setToolTip("Salva a imagem exibida na prévia em um novo arquivo (Ctrl+S)")
        self._btn_desfazer = self._botao("Desfazer", "undo", "Ghost", self.undoRequested.emit)
        self._btn_desfazer.setToolTip("Desfaz o último processo aplicado (Ctrl+Z)")
        self._btn_original = self._botao("Original", "reset", "Ghost", self.resetRequested.emit)
        self._btn_original.setToolTip("Descarta todos os processos aplicados nesta aba")
        linha_hist = QHBoxLayout()
        linha_hist.setSpacing(4)
        linha_hist.addWidget(self._btn_desfazer)
        linha_hist.addWidget(self._btn_original)
        linha_hist.addStretch(1)
        self._status = _label("", "Muted")
        self._status.setWordWrap(True)

        # --- resultado e histórico ---
        self._info_box = QWidget()
        self._info = QGridLayout(self._info_box)
        self._info.setContentsMargins(0, 0, 0, 0)
        self._info.setHorizontalSpacing(12)
        self._info.setVerticalSpacing(6)
        self._info.setColumnStretch(0, 1)
        self._hist_box = QWidget()
        self._hist = QVBoxLayout(self._hist_box)
        self._hist.setContentsMargins(0, 0, 0, 0)
        self._hist.setSpacing(6)

        corpo = QWidget()
        cl = QVBoxLayout(corpo)
        cl.setContentsMargins(16, 4, 16, 16)
        cl.setSpacing(8)
        cl.addWidget(self._chips)
        cl.addWidget(self._nome)
        cl.addWidget(self._detalhe)
        cl.addSpacing(6)
        cl.addWidget(self._form_box)
        cl.addWidget(self._padrao, 0, Qt.AlignmentFlag.AlignLeft)
        cl.addSpacing(4)
        cl.addWidget(_divisor())
        cl.addSpacing(4)
        cl.addWidget(self._auto)
        cl.addWidget(self._btn_preview)
        cl.addSpacing(2)
        cl.addWidget(self._btn_aplicar)
        cl.addWidget(self._btn_exportar)
        cl.addLayout(linha_hist)
        cl.addWidget(self._status)
        cl.addSpacing(4)
        cl.addWidget(_divisor())
        cl.addSpacing(4)
        cl.addWidget(_label("RESULTADO", "SectionTitle"))
        cl.addWidget(self._info_box)
        cl.addSpacing(8)
        cl.addWidget(_label("HISTÓRICO DA ABA", "SectionTitle"))
        cl.addWidget(self._hist_box)
        cl.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(corpo)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        titulo = QHBoxLayout()
        titulo.setContentsMargins(16, 14, 16, 6)
        titulo.setSpacing(8)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("sliders", theme.FG_MUTED, 15))
        titulo.addWidget(ic)
        titulo.addWidget(_label("Parâmetros", "PanelTitle"))
        titulo.addStretch(1)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(1, 1, 1, 1)
        lay.setSpacing(0)
        lay.addLayout(titulo)
        lay.addWidget(scroll, 1)

        self._auto_mudou(True)
        self.set_operation(None)
        self.set_info(None)
        self.set_history([])
        self.set_state(has_image=False, has_preview=False, can_undo=False)

    def _botao(self, texto: str, icone: str, nome: str | None, slot, cor: str | None = None) -> QPushButton:
        b = QPushButton(f" {texto}")  # espaço entre ícone e texto
        if nome:
            b.setObjectName(nome)
        b.setIcon(icons.icon(icone, cor or theme.FG_MUTED, 15, active=cor or theme.FG))
        b.setIconSize(QSize(15, 15))
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(slot)
        return b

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
        _limpar(self._form)
        self._controles = []
        if op is None:
            self._chips.hide()
            self._nome.setText("Nenhum processo")
            self._detalhe.setText("Escolha um processo na lista à esquerda para ajustar os parâmetros.")
            self._detalhe.show()
            self._form_box.hide()
            self._padrao.hide()
            return
        self._chips.show()
        self._categoria.setText(op.category)
        self._tipos.setText(" · ".join(_TIPOS[k] for k in ("gray", "rgb") if k in op.supports))
        self._nome.setText(op.name)
        self._detalhe.setText("Este processo não tem parâmetros.")
        self._detalhe.setVisible(not op.params)
        lembrados = self._memoria.get(op.id, {})
        for p in op.params:
            c = ParamControl(p)
            if p.name in lembrados:
                c.set_value(lembrados[p.name])
            c.changed.connect(self.paramsChanged)
            self._form.addWidget(c)
            self._controles.append(c)
        self._form_box.setVisible(bool(op.params))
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
        self._btn_preview.setEnabled(has_image and self._op is not None)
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
        """Mostra as métricas de ``Result.info`` como pares chave e valor.

        Args:
            info: Métricas em texto, ou ``None`` para limpar.
        """
        _limpar(self._info)
        self._info_dict = dict(info or {})
        if not info:
            self._info.addWidget(_label("Sem resultado ainda.", "Muted"), 0, 0, 1, 2)
            return
        for i, (k, v) in enumerate(info.items()):
            chave = _label(k, "InfoKey")
            chave.setWordWrap(True)
            valor = _label(v, "InfoVal")
            valor.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            valor.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self._info.addWidget(chave, i, 0)
            self._info.addWidget(valor, i, 1)

    def info_text(self) -> str:
        """Métricas exibidas, em texto (``"chave: valor"`` por linha)."""
        return "\n".join(f"{k}: {v}" for k, v in self._info_dict.items())

    def set_history(self, passos: list[str]) -> None:
        """Mostra os processos já aplicados na aba, em ordem.

        Args:
            passos: Descrições dos processos aplicados.
        """
        _limpar(self._hist)
        if not passos:
            self._hist.addWidget(_label("Imagem original, nenhum processo aplicado.", "Muted"))
            return
        for i, p in enumerate(passos, 1):
            linha = QHBoxLayout()
            linha.setSpacing(8)
            num = _label(str(i), "StepNum")
            num.setFixedSize(18, 18)
            num.setAlignment(Qt.AlignmentFlag.AlignCenter)
            texto = _label(p, "Muted")
            texto.setWordWrap(True)
            linha.addWidget(num, 0, Qt.AlignmentFlag.AlignTop)
            linha.addWidget(texto, 1)
            self._hist.addLayout(linha)
