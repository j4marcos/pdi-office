"""Janela principal: lista de processos, abas de arquivos, parâmetros e barra de status.

Layout inspirado no VS Code::

    ┌───────────┬──────────────────────────────────────────────────┬────────────────┐
    │ logo/menu │ [aba 1] [aba 2] [+]                              │ parâmetros     │
    │ processos │                                                  │                │
    │ (grupos)  │  original / atual        │  prévia do processo   │ ações, info    │
    └──────────────────────── barra de status (imagem aberta) ──────────────────────┘
"""

from pathlib import Path

from PySide6.QtCore import QEvent, QObject, QSize, Qt, QTimer
from PySide6.QtGui import QAction, QIcon, QKeySequence
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QSplitter,
    QTabBar,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from pdi.core import image_io, registry
from pdi.core.types import Operation, Result
from pdi.gui import icons, theme
from pdi.gui.image_tab import ImageTab
from pdi.gui.operation_list import OperationList
from pdi.gui.param_panel import ParamPanel
from pdi.gui.welcome import WelcomePage
from pdi.gui.worker import OperationWorker

APP_NAME = "PDI Office"
PROJECT_NAME = "projeto-DPI"
DEBOUNCE_MS = 180  # espera depois de mexer num parâmetro antes de recalcular a prévia
_TIPO_TEXTO = {"gray": "Cinza · 8 bits", "rgb": "RGB · 24 bits"}


def _pngs(urls) -> list[Path]:
    """Arquivos ``.png`` locais em uma lista de ``QUrl`` (arrastar e soltar)."""
    return [Path(u.toLocalFile()) for u in urls if u.isLocalFile() and u.toLocalFile().lower().endswith(".png")]


def _tamanho(n: int) -> str:
    for unidade in ("B", "KB", "MB"):
        if n < 1024 or unidade == "MB":
            return f"{n:.0f} {unidade}" if unidade == "B" else f"{n:.1f} {unidade}"
        n /= 1024
    return ""


def step_label(op: Operation, params: dict) -> str:
    """Descrição de um processo aplicado, por exemplo ``"Mediana (ksize=5)"``.

    Args:
        op: Operação aplicada.
        params: Parâmetros usados.

    Returns:
        Nome da operação seguido dos parâmetros entre parênteses.
    """
    if not params:
        return op.name
    partes = ", ".join(f"{k}={v:g}" if isinstance(v, float) else f"{k}={v}" for k, v in params.items())
    return f"{op.name} ({partes})"



class EditorTabBar(QTabBar):
    """Barra de abas no estilo VS Code: o "x" só aparece na aba ativa e na aba sob o mouse."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setMouseTracking(True)
        self._hover = -1
        self.currentChanged.connect(lambda _i: self.refresh_close())

    def refresh_close(self) -> None:
        """Mostra o ícone de fechar só onde deve (o botão continua no lugar para a largura não mudar)."""
        for i in range(self.count()):
            b = self.tabButton(i, QTabBar.ButtonPosition.RightSide)
            if b is not None:
                b.setIcon(b.property("icone") if i in (self.currentIndex(), self._hover) else QIcon())

    def _set_hover(self, i: int) -> None:
        if i != self._hover:
            self._hover = i
            self.refresh_close()

    def mouseMoveEvent(self, event) -> None:  # noqa: N802 (nome do Qt)
        super().mouseMoveEvent(event)
        self._set_hover(self.tabAt(event.position().toPoint()))

    def leaveEvent(self, event) -> None:  # noqa: N802
        super().leaveEvent(event)
        self._set_hover(-1)

    def tabLayoutChange(self) -> None:  # noqa: N802
        super().tabLayoutChange()
        self.refresh_close()


class MainWindow(QMainWindow):
    """Janela do aplicativo."""

    def __init__(self, ops: list[Operation] | None = None) -> None:
        """Monta a janela.

        Args:
            ops: Operações exibidas; por padrão todas as registradas em ``registry``.
        """
        super().__init__()
        self.ops = ops if ops is not None else registry.all_ops()
        self.setWindowTitle(APP_NAME)
        self.resize(1440, 860)
        self.setMinimumSize(960, 560)

        self._worker: OperationWorker | None = None
        self._worker_req: tuple | None = None     # (aba, op, params) da execução em andamento
        self._pendente = False                    # chegou pedido novo enquanto o worker rodava
        self._debounce = QTimer(self, singleShot=True, interval=DEBOUNCE_MS)
        self._debounce.timeout.connect(self.run_preview)

        # --- centro: abas ---------------------------------------------------------------------
        self.tabs = QTabWidget()
        self.tabs.setTabBar(EditorTabBar())
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideMiddle)
        self.tabs.tabCloseRequested.connect(self.close_tab)
        self.tabs.currentChanged.connect(self._aba_mudou)
        self.tabs.setIconSize(QSize(14, 14))
        self.tabs.tabBar().setDrawBase(False)
        self._icone_aba = icons.icon("image", theme.ACCENT_TEXT, 14)
        nova = QToolButton()
        nova.setObjectName("NewTab")
        nova.setIcon(icons.icon("plus", theme.FG_MUTED, 16, active=theme.FG))
        nova.setCursor(Qt.CursorShape.PointingHandCursor)
        nova.setToolTip("Nova aba (Ctrl+T)")
        nova.setAutoRaise(True)
        nova.clicked.connect(self.new_tab)
        self.tabs.setCornerWidget(nova, Qt.Corner.TopRightCorner)

        # --- laterais ------------------------------------------------------------------------
        self.op_list = OperationList(self.ops)
        self.op_list.operationSelected.connect(self._op_mudou)
        self.panel = ParamPanel()
        self.panel.paramsChanged.connect(self._params_mudaram)
        self.panel.previewRequested.connect(self.run_preview)
        self.panel.applyRequested.connect(self.apply)
        self.panel.exportRequested.connect(self.export)
        self.panel.undoRequested.connect(self.undo)
        self.panel.resetRequested.connect(self.reset)

        self.centro = QFrame()
        self.centro.setObjectName("Editor")
        cl = QVBoxLayout(self.centro)
        cl.setContentsMargins(1, 1, 1, 1)
        cl.addWidget(self.tabs)

        self.split = QSplitter(Qt.Orientation.Horizontal)
        self.split.setObjectName("MainSplit")
        self.split.addWidget(self.op_list)
        self.split.addWidget(self.centro)
        self.split.addWidget(self.panel)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes([250, 900, 310])
        self.split.setCollapsible(1, False)

        # --- barras --------------------------------------------------------------------------
        self._criar_acoes()
        self.op_list.set_header(self._marca())
        status = self._barra_status()

        corpo = QWidget()
        corpo.setObjectName("Root")
        corpo.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        lay = QVBoxLayout(corpo)
        lay.setContentsMargins(theme.GAP, theme.GAP, theme.GAP, 0)
        lay.setSpacing(0)
        lay.addWidget(self.split, 1)
        lay.addWidget(status)
        self.setCentralWidget(corpo)

        self.setAcceptDrops(True)
        app = QApplication.instance()
        if app is not None:
            app.installEventFilter(self)  # arrastar e soltar em qualquer ponto da janela
        self.new_tab()

    # === barras ===================================================================================
    def _criar_acoes(self) -> None:
        def acao(texto, atalho, slot, menu_tip=None):
            a = QAction(texto, self)
            if atalho:
                a.setShortcut(QKeySequence(atalho))
            a.triggered.connect(slot)
            if menu_tip:
                a.setToolTip(menu_tip)
            self.addAction(a)  # atalhos funcionam sem barra de menu
            return a

        self.act_open = acao("Abrir arquivos…", "Ctrl+O", self.open_dialog)
        self.act_new = acao("Nova aba", "Ctrl+T", self.new_tab)
        self.act_export = acao("Exportar PNG…", "Ctrl+S", self.export)
        self.act_close = acao("Fechar aba", "Ctrl+W", lambda: self.close_tab(self.tabs.currentIndex()))
        self.act_quit = acao("Sair", "Ctrl+Q", self.close)
        self.act_apply = acao("Aplicar processo", "Ctrl+Return", self.apply)
        self.act_undo = acao("Desfazer processo", "Ctrl+Z", self.undo)
        self.act_reset = acao("Voltar à original", None, self.reset)
        self.act_left = acao("Barra de processos", "Ctrl+B", lambda: self._alternar(self.op_list))
        self.act_right = acao("Barra de parâmetros", "Ctrl+Alt+B", lambda: self._alternar(self.panel))
        self.act_fit = acao("Ajustar à janela", "Ctrl+0", lambda: self._zoom(None))
        self.act_100 = acao("Tamanho real (100%)", "Ctrl+1", lambda: self._zoom(1.0))
        self.act_zin = acao("Aproximar", "Ctrl+=", lambda: self._zoom(1.25, rel=True))
        self.act_zout = acao("Afastar", "Ctrl+-", lambda: self._zoom(0.8, rel=True))
        for a in (self.act_left, self.act_right):
            a.setCheckable(True)
            a.setChecked(True)

    def _marca(self) -> QWidget:
        """Topo da barra lateral: logo, nome do app, projeto e o menu com todas as ações."""
        marca = QWidget()
        marca.setObjectName("Brand")
        lay = QHBoxLayout(marca)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(9)

        logo = QLabel()
        logo.setObjectName("Logo")
        logo.setFixedSize(28, 28)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setPixmap(icons.pixmap("logo", "#ffffff", 16))
        nome = QLabel(APP_NAME)
        nome.setObjectName("AppName")
        projeto = QLabel(PROJECT_NAME)
        projeto.setObjectName("ProjectName")
        textos = QVBoxLayout()
        textos.setContentsMargins(0, 0, 0, 0)
        textos.setSpacing(0)
        textos.addWidget(nome)
        textos.addWidget(projeto)

        menu = QMenu(self)
        grupos = {
            "Arquivo": [self.act_open, self.act_new, None, self.act_export, None, self.act_close, self.act_quit],
            "Editar": [self.act_apply, self.act_undo, self.act_reset],
            "Exibir": [self.act_left, self.act_right, None, self.act_fit, self.act_100, self.act_zin, self.act_zout],
        }
        for titulo, acoes in grupos.items():
            sub = menu.addMenu(titulo)
            for a in acoes:
                sub.addSeparator() if a is None else sub.addAction(a)
        self.btn_menu = QToolButton()
        self.btn_menu.setObjectName("BrandMenu")
        self.btn_menu.setIcon(icons.icon("menu", theme.FG_MUTED, 16, active=theme.FG))
        self.btn_menu.setToolTip("Menu")
        self.btn_menu.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_menu.setMenu(menu)
        self.btn_menu.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)

        lay.addWidget(logo)
        lay.addLayout(textos)
        lay.addStretch(1)
        lay.addWidget(self.btn_menu)
        return marca

    def _barra_status(self) -> QWidget:
        barra = QWidget()
        barra.setObjectName("StatusBar")
        barra.setFixedHeight(30)
        lay = QHBoxLayout(barra)
        lay.setContentsMargins(4, 0, 4, 0)
        lay.setSpacing(14)

        self.st_tipo = QLabel()
        self.st_tipo.setObjectName("Chip")
        self.st_dim = QLabel()
        self.st_arquivo = QLabel()
        self.st_avisos = QLabel()
        self.st_avisos.setObjectName("ChipWarn")
        self.st_pixel = QLabel()
        self.st_tempo = QLabel()
        self.st_zoom = QLabel()
        for w in (self.st_tipo, self.st_dim, self.st_arquivo, self.st_avisos):
            lay.addWidget(w)
        lay.addStretch(1)
        for icone, w in (("crosshair", self.st_pixel), ("clock", self.st_tempo), ("zoom", self.st_zoom)):
            par = QWidget()
            pl = QHBoxLayout(par)
            pl.setContentsMargins(0, 0, 0, 0)
            pl.setSpacing(5)
            ic = QLabel()
            ic.setPixmap(icons.pixmap(icone, theme.FG_DIM, 13))
            pl.addWidget(ic)
            pl.addWidget(w)
            lay.addWidget(par)
        return barra

    def _alternar(self, w: QWidget) -> None:
        w.setVisible(not w.isVisible())
        (self.act_left if w is self.op_list else self.act_right).setChecked(w.isVisible())

    def _zoom(self, z: float | None, rel: bool = False) -> None:
        tab = self.current_tab()
        if tab is None:
            return
        if z is None:
            tab.left.fit()
            tab.left.sync_partner()
        elif rel:
            tab.left.zoom_by(z)
        else:
            tab.left.set_zoom(z)

    # === abas =====================================================================================
    def current_tab(self) -> ImageTab | None:
        """Aba de imagem ativa (``None`` se a aba ativa for a página de abertura)."""
        w = self.tabs.currentWidget()
        return w if isinstance(w, ImageTab) else None

    def image_tabs(self) -> list[ImageTab]:
        """Todas as abas de imagem abertas, na ordem das abas."""
        return [w for i in range(self.tabs.count()) if isinstance(w := self.tabs.widget(i), ImageTab)]

    def new_tab(self) -> None:
        """Abre (ou foca) uma aba nova com o botão de abrir arquivos e a área de soltar."""
        for i in range(self.tabs.count()):
            if isinstance(self.tabs.widget(i), WelcomePage):
                self.tabs.setCurrentIndex(i)
                return
        page = WelcomePage()
        page.openRequested.connect(self.open_dialog)
        page.samplesRequested.connect(self.open_files)
        i = self.tabs.addTab(page, icons.icon("plus", theme.FG_MUTED, 14), "Nova aba")
        self._botao_fechar(page)
        self.tabs.setCurrentIndex(i)

    def _botao_fechar(self, w: QWidget) -> None:
        b = QToolButton()
        b.setObjectName("TabClose")
        icone = icons.icon("x", theme.FG_MUTED, 14, active=theme.FG)
        b.setProperty("icone", icone)
        b.setIcon(icone)
        b.setFixedSize(20, 20)
        b.setIconSize(QSize(14, 14))
        b.setToolTip("Fechar (Ctrl+W)")
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        b.clicked.connect(lambda: self.close_tab(self.tabs.indexOf(w)))
        self.tabs.tabBar().setTabButton(self.tabs.indexOf(w), QTabBar.ButtonPosition.RightSide, b)
        self.tabs.tabBar().refresh_close()

    def open_dialog(self) -> None:
        """Mostra o diálogo de abrir (vários arquivos ``.png``)."""
        tab = self.current_tab()
        pasta = str(tab.path.parent) if tab else ""
        nomes, _ = QFileDialog.getOpenFileNames(self, "Abrir imagens", pasta, "Imagens PNG (*.png);;Todos os arquivos (*)")
        if nomes:
            self.open_files([Path(n) for n in nomes])

    def open_files(self, paths: list[Path]) -> list[ImageTab]:
        """Abre cada arquivo em uma aba (ou foca a aba se já estiver aberto).

        Args:
            paths: Arquivos a abrir.

        Returns:
            As abas abertas ou focadas. Arquivos inválidos são listados em uma mensagem.
        """
        abertas, erros = [], []
        for p in paths:
            p = Path(p)
            existente = next((t for t in self.image_tabs() if t.path.resolve() == p.resolve()), None)
            if existente is not None:
                abertas.append(existente)
                continue
            try:
                img, avisos = image_io.load_image(p)
            except ValueError as erro:
                erros.append(str(erro))
                continue
            tab = ImageTab(p, img, avisos)
            tab.zoomChanged.connect(self._mostrar_zoom)
            tab.pixelHovered.connect(self.st_pixel.setText)
            tab.previewSelectionChanged.connect(self._atualizar_estado)
            # a aba "Nova aba" ativa é substituída pelo primeiro arquivo
            atual = self.tabs.currentWidget()
            if isinstance(atual, WelcomePage) and not abertas:
                i = self.tabs.indexOf(atual)
                self.tabs.removeTab(i)
                atual.deleteLater()
                i = self.tabs.insertTab(i, tab, self._icone_aba, tab.title())
            else:
                i = self.tabs.addTab(tab, self._icone_aba, tab.title())
            self.tabs.setTabToolTip(i, str(p))
            self._botao_fechar(tab)
            abertas.append(tab)
        if abertas:
            self.tabs.setCurrentWidget(abertas[-1])
        if erros:
            QMessageBox.warning(self, "Não foi possível abrir", "\n".join(erros))
        return abertas

    def close_tab(self, i: int) -> None:
        """Fecha a aba ``i`` (pede confirmação se houver processos aplicados não exportados).

        Args:
            i: Índice da aba.
        """
        if i < 0:
            return
        w = self.tabs.widget(i)
        if isinstance(w, ImageTab) and w.modified and not getattr(w, "exported", False):
            r = QMessageBox.question(
                self, "Fechar aba",
                f"{w.path.name} tem {len(w.steps)} processo(s) aplicado(s) que não foram exportados. Fechar mesmo assim?",
            )
            if r != QMessageBox.StandardButton.Yes:
                return
        self.tabs.removeTab(i)
        w.deleteLater()
        if self.tabs.count() == 0:
            self.new_tab()

    def _aba_mudou(self, _i: int) -> None:
        tab = self.current_tab()
        self.op_list.set_image_kind(tab.kind if tab else None)
        self._atualizar_barras()
        if tab is not None and not self._resultado_valido(tab):
            self._pedir_previa(imediato=True)
        self._atualizar_estado()

    def _atualizar_titulo(self, tab: ImageTab) -> None:
        i = self.tabs.indexOf(tab)
        if i >= 0:
            self.tabs.setTabText(i, tab.title())

    # === processo e prévia ========================================================================
    def _op_mudou(self, op: Operation | None) -> None:
        self.panel.set_operation(op)
        tab = self.current_tab()
        if tab is not None:
            if op is None:
                tab.clear_result()
            self._pedir_previa(imediato=True)
        self.panel.set_info(None)
        self.panel.set_status("")
        self._atualizar_estado()

    def _params_mudaram(self) -> None:
        self._atualizar_estado()
        if self.panel.auto_preview():
            self._pedir_previa()

    def _pedir_previa(self, imediato: bool = False) -> None:
        if not self.panel.auto_preview():
            return
        if imediato:
            self._debounce.stop()
            self.run_preview()
        else:
            self._debounce.start()

    def _resultado_valido(self, tab: ImageTab) -> bool:
        op = self.panel.operation()
        return (
            op is not None and tab.result is not None
            and tab.result_op_id == op.id and tab.result_params == self.panel.params()
        )

    def run_preview(self) -> None:
        """Roda o processo selecionado sobre a imagem de trabalho da aba ativa, em segundo plano."""
        tab, op = self.current_tab(), self.panel.operation()
        if tab is None or op is None:
            return
        if tab.kind not in op.supports:
            tab.clear_result(f"{op.name} não se aplica a imagens {_TIPO_TEXTO[tab.kind].split(' ·')[0].lower()}.")
            return
        if self._worker is not None:  # uma execução por vez; o pedido mais recente roda em seguida
            self._pendente = True
            return
        params = self.panel.params()
        self._worker_req = (tab, op, params, tab.current)
        self._pendente = False
        tab.set_busy(op.name)
        self.panel.set_status("Processando…")
        self.st_tempo.setText("processando…")
        w = OperationWorker(op, tab.current, params, self)
        w.succeeded.connect(self._previa_ok)
        w.failed.connect(self._previa_erro)
        w.finished.connect(self._worker_terminou)
        self._worker = w
        w.start()

    def _previa_ok(self, res: Result) -> None:
        tab, op, params, base = self._worker_req
        if tab not in self.image_tabs() or base is not tab.current:  # aba fechada ou imagem mudou
            return
        tab.set_result(op.id, op.name, params, res)
        if tab is self.current_tab():
            self.panel.set_info(res.info)
            self.panel.set_status("")
            self.st_tempo.setText(res.info.get("Tempo de execução", ""))
            self.st_tempo.setToolTip(f"Tempo de execução de {op.name}")

    def _previa_erro(self, msg: str) -> None:
        tab, op, _params, _base = self._worker_req
        if tab in self.image_tabs():
            tab.clear_result(msg)
        if tab is self.current_tab():
            self.panel.set_status(msg, "Error")
            self.panel.set_info(None)
            self.st_tempo.setText("erro")

    def _worker_terminou(self) -> None:
        self._worker.deleteLater()
        self._worker, self._worker_req = None, None
        if self._pendente:
            self._pendente = False
            self.run_preview()
        self._atualizar_estado()

    def wait_idle(self, timeout_ms: int = 10_000) -> bool:
        """Espera a prévia (e pedidos pendentes) terminar processando eventos. Útil em testes.

        Args:
            timeout_ms: Tempo máximo de espera.

        Returns:
            ``True`` se terminou dentro do prazo.
        """
        from PySide6.QtCore import QDeadlineTimer

        prazo = QDeadlineTimer(timeout_ms)
        app = QApplication.instance()
        while not prazo.hasExpired():
            app.processEvents()
            if self._worker is None and not self._debounce.isActive() and not self._pendente:
                return True
            if self._worker is not None:
                self._worker.wait(20)
        return False

    # === ações ====================================================================================
    def apply(self) -> None:
        """Aplica o processo: a saída exibida na prévia vira a imagem de trabalho da aba."""
        tab, op = self.current_tab(), self.panel.operation()
        if tab is None or op is None or not self._resultado_valido(tab) or self._worker is not None:
            return
        if not tab.apply(step_label(op, tab.result_params)):
            return
        tab.exported = False
        self._depois_de_mudar_base(tab, f"Aplicado: {op.name}")

    def undo(self) -> None:
        """Desfaz o último processo aplicado na aba ativa."""
        tab = self.current_tab()
        if tab is not None and tab.undo():
            self._depois_de_mudar_base(tab, "Último processo desfeito")

    def reset(self) -> None:
        """Volta a aba ativa para a imagem original do arquivo."""
        tab = self.current_tab()
        if tab is not None and tab.steps:
            tab.reset()
            self._depois_de_mudar_base(tab, "Imagem original restaurada")

    def _depois_de_mudar_base(self, tab: ImageTab, msg: str) -> None:
        self._atualizar_titulo(tab)
        self.op_list.set_image_kind(tab.kind)  # ex.: um canal da decomposição RGB é cinza
        self.panel.set_status(msg)
        self.panel.set_info(None)
        self._atualizar_barras()
        self._pedir_previa(imediato=True)
        self._atualizar_estado()

    def export(self) -> None:
        """Salva em ``.png`` a saída exibida na prévia (ou a imagem de trabalho, se não houver prévia)."""
        tab = self.current_tab()
        if tab is None:
            return
        saida = tab.preview_image() if self._resultado_valido(tab) else None
        op = self.panel.operation()
        if saida is not None:
            sufixo = op.id + (f"_{saida[0]}" if len(tab.result.images) > 1 else "")
            img = saida[1]
        else:
            sufixo, img = ("processada" if tab.steps else "copia"), tab.current
        sufixo = "".join(c if c.isalnum() or c in "-_" else "_" for c in sufixo.lower())
        sugestao = tab.path.with_name(f"{tab.path.stem}_{sufixo}.png")
        nome, _ = QFileDialog.getSaveFileName(self, "Exportar PNG", str(sugestao), "Imagem PNG (*.png)")
        if not nome:
            return
        self.export_to(Path(nome), img)

    def export_to(self, path: Path, img) -> Path | None:
        """Grava ``img`` em ``path`` e informa o resultado no painel.

        Args:
            path: Destino (``.png`` é acrescentado se faltar).
            img: Imagem ``uint8`` cinza ou RGB.

        Returns:
            Caminho gravado, ou ``None`` se falhou.
        """
        try:
            final = image_io.save_image(path, img)
        except (ValueError, OSError) as erro:
            self.panel.set_status(f"Falha ao exportar: {erro}", "Error")
            return None
        tab = self.current_tab()
        if tab is not None:
            tab.exported = True
        self.panel.set_status(f"Exportado: {final.name}")
        return final

    # === estado das barras ========================================================================
    def _atualizar_estado(self) -> None:
        tab = self.current_tab()
        if tab is None:
            self.panel.set_state(has_image=False, has_preview=False, can_undo=False)
            self.panel.set_history([])
            return
        tem_previa = self._resultado_valido(tab) and tab.preview_image() is not None and self._worker is None
        self.panel.set_state(has_image=True, has_preview=tem_previa, can_undo=bool(tab.steps))
        self.panel.set_history([s.label for s in tab.steps])

    def _atualizar_barras(self) -> None:
        tab = self.current_tab()
        if tab is None:
            self.setWindowTitle(APP_NAME)
            for w in (self.st_tipo, self.st_dim, self.st_arquivo, self.st_avisos, self.st_pixel, self.st_tempo, self.st_zoom):
                w.setText("")
            self.st_tipo.setText("Nenhuma imagem aberta")
            self.st_avisos.hide()
            return
        img = tab.current
        h, w = img.shape[:2]
        self.st_arquivo.setToolTip(str(tab.path))
        self.setWindowTitle(f"{tab.title()} — {APP_NAME}")
        self.st_tipo.setText(_TIPO_TEXTO[tab.kind])
        self.st_dim.setText(f"{w} × {h} px")
        self.st_arquivo.setText(f"{tab.path.name} · {_tamanho(tab.file_size)}")
        self.st_avisos.setText(" ".join(tab.warnings))
        self.st_avisos.setVisible(bool(tab.warnings))
        self._mostrar_zoom(tab.zoom())

    def _mostrar_zoom(self, z: float) -> None:
        self.st_zoom.setText(f"{z * 100:.0f}%")

    # === eventos ==================================================================================
    def eventFilter(self, obj: QObject, ev: QEvent) -> bool:  # noqa: N802 (nome do Qt)
        t = ev.type()
        if t in (QEvent.Type.DragEnter, QEvent.Type.DragMove) and isinstance(obj, QWidget) and obj.window() is self:
            if ev.mimeData().hasUrls() and _pngs(ev.mimeData().urls()):
                ev.acceptProposedAction()
                self._destacar_drop(True)
                return True
        elif t == QEvent.Type.DragLeave and isinstance(obj, QWidget) and obj.window() is self:
            self._destacar_drop(False)
        elif t == QEvent.Type.Drop and isinstance(obj, QWidget) and obj.window() is self:
            self._destacar_drop(False)
            arquivos = _pngs(ev.mimeData().urls()) if ev.mimeData().hasUrls() else []
            if arquivos:
                ev.acceptProposedAction()
                self.open_files(arquivos)
                return True
        return super().eventFilter(obj, ev)

    def _destacar_drop(self, ativo: bool) -> None:
        w = self.tabs.currentWidget()
        if isinstance(w, WelcomePage):
            w.set_drag_active(ativo)

    def closeEvent(self, ev) -> None:  # noqa: N802
        if self._worker is not None:  # não destruir a QThread em execução
            self._worker.wait(5000)
        app = QApplication.instance()
        if app is not None:
            app.removeEventFilter(self)
        super().closeEvent(ev)
