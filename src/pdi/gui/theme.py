"""Tema escuro moderno: painéis flutuantes arredondados, acento violeta e tipografia limpa."""

# Paleta (usada também nos widgets que pintam à mão e nos gráficos)
BG_APP = "#0c0d10"       # fundo da janela (aparece nos espaços entre os painéis)
BG_PANEL = "#15161a"     # painéis: barras laterais e área central
BG_CANVAS = "#101114"    # fundo da área da imagem
BG_ELEV = "#1d1f25"      # campos, botões secundários, aba ativa
BG_HOVER = "#23252c"
BG_TABS = "#0f1013"      # faixa das abas (abas inativas)
BG_TAB_HOVER = "#18191e"
BORDER = "#24262d"
BORDER_STRONG = "#30333b"
FG = "#e7e8ec"
FG_MUTED = "#8b909a"
FG_DIM = "#50545d"
ACCENT = "#7c6cff"
ACCENT_HOVER = "#9184ff"
ACCENT_SOFT = "rgba(124, 108, 255, 0.16)"
ACCENT_TEXT = "#c4bcff"
ERROR = "#ff7b72"
WARNING = "#e3b341"
SUCCESS = "#3fb950"

# Nomes usados pelos gráficos
BG = BG_CANVAS
FG_DISABLED = FG_DIM

RADIUS = 10       # painéis
RADIUS_SM = 7     # botões, campos, itens
GAP = 6           # espaço entre os painéis

FONT_FAMILIES = ["Inter", "Geist", "SF Pro Text", "Segoe UI Variable Text", "Segoe UI", "Cantarell", "Ubuntu", "Noto Sans"]

STYLESHEET = f"""
QWidget {{
    background: transparent;
    color: {FG};
    font-size: 13px;
}}
QMainWindow, #Root {{ background: {BG_APP}; }}
QToolTip {{
    background: {BG_ELEV};
    color: {FG};
    border: 1px solid {BORDER_STRONG};
    border-radius: 6px;
    padding: 5px 8px;
}}

/* ---------- painéis flutuantes ---------- */
#Panel {{
    background: {BG_PANEL};
    border: 1px solid {BORDER};
    border-radius: {RADIUS}px;
}}
#PanelTitle {{ color: {FG}; font-size: 13px; font-weight: 600; }}
#SectionTitle {{
    color: {FG_MUTED};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 0.6px;
}}
#OpTitle {{ font-size: 17px; font-weight: 600; }}
#Muted {{ color: {FG_MUTED}; font-size: 12px; }}
#Error {{ color: {ERROR}; font-size: 12px; }}
#Warning {{ color: {WARNING}; font-size: 12px; }}
#Chip {{
    background: {ACCENT_SOFT};
    color: {ACCENT_TEXT};
    border-radius: 9px;
    padding: 2px 9px;
    font-size: 11px;
    font-weight: 600;
}}
#ChipMuted {{
    background: {BG_ELEV};
    color: {FG_MUTED};
    border-radius: 9px;
    padding: 2px 9px;
    font-size: 11px;
}}
#ChipWarn {{
    background: rgba(227, 179, 65, 0.14);
    color: {WARNING};
    border-radius: 9px;
    padding: 2px 9px;
    font-size: 11px;
}}
#Divider {{ background: {BORDER}; max-height: 1px; min-height: 1px; }}
#InfoKey {{ color: {FG_MUTED}; font-size: 12px; }}
#InfoVal {{ color: {FG}; font-size: 12px; font-weight: 600; }}
#StepNum {{
    background: {ACCENT_SOFT};
    color: {ACCENT_TEXT};
    border-radius: 9px;
    font-size: 10px;
    font-weight: 700;
}}

/* ---------- marca (topo da barra lateral) e barra de status ---------- */
#StatusBar QLabel {{ color: {FG_MUTED}; font-size: 12px; }}
#AppName {{ color: {FG}; font-size: 14px; font-weight: 700; }}
#ProjectName {{ color: {FG_MUTED}; font-size: 11px; }}
#Logo {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8b7bff, stop:1 #4f8cff);
    border-radius: 8px;
}}
#BrandMenu {{ background: transparent; border: none; border-radius: 6px; padding: 5px; }}
#BrandMenu:hover {{ background: {BG_HOVER}; }}
#BrandMenu::menu-indicator {{ image: none; width: 0; }}
#StatusBar #Chip {{ font-size: 11px; }}

/* ---------- lista de processos ---------- */
QTreeWidget {{
    background: transparent;
    border: none;
    show-decoration-selected: 0;
}}
QTreeWidget::item {{
    border-radius: {RADIUS_SM}px;
    padding: 5px 4px;
    margin: 1px 0;
    color: {FG};
}}
QTreeWidget::item:hover {{ background: {BG_HOVER}; }}
QTreeWidget::item:selected {{ background: {ACCENT_SOFT}; color: {ACCENT_TEXT}; }}
QTreeWidget::item:disabled {{ color: {FG_DIM}; }}
QTreeWidget::branch {{ background: transparent; image: none; border: none; }}

/* ---------- campos ---------- */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {BG_ELEV};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM}px;
    padding: 5px 8px;
    selection-background-color: {ACCENT};
}}
QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{ border: 1px solid {BORDER_STRONG}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QSpinBox, QDoubleSpinBox {{ padding: 2px 8px; font-weight: 600; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 0; border: none; }}
QComboBox QAbstractItemView {{
    background: {BG_ELEV};
    border: 1px solid {BORDER_STRONG};
    selection-background-color: {ACCENT_SOFT};
}}

QSlider {{ min-height: 22px; }}
QSlider::groove:horizontal {{
    height: 4px;
    background: {BG_HOVER};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #5f8bff, stop:1 {ACCENT});
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: white;
    border: 3px solid {ACCENT};
    width: 10px;
    height: 10px;
    margin: -6px 0;
    border-radius: 8px;
}}
QSlider::handle:horizontal:hover {{ border: 3px solid {ACCENT_HOVER}; }}

/* ---------- botões ---------- */
QPushButton {{
    background: {BG_ELEV};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM}px;
    padding: 7px 12px;
}}
QPushButton:hover {{ background: {BG_HOVER}; border: 1px solid {BORDER_STRONG}; }}
QPushButton:pressed {{ background: {BORDER}; }}
QPushButton:disabled {{ color: {FG_DIM}; background: transparent; border: 1px solid {BORDER}; }}
QPushButton#Primary {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #8b7bff, stop:1 #6a5cf5);
    border: 1px solid #8f82ff;
    color: white;
    font-weight: 600;
    padding: 9px 12px;
}}
QPushButton#Primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#Primary:disabled {{ background: {BG_ELEV}; border: 1px solid {BORDER}; color: {FG_DIM}; }}
QPushButton#Ghost {{
    background: transparent;
    border: none;
    color: {FG_MUTED};
    padding: 4px 6px;
}}
QPushButton#Ghost:hover {{ color: {FG}; background: {BG_HOVER}; }}
QPushButton#Ghost:disabled {{ color: {FG_DIM}; background: transparent; }}

/* escolhas em botões segmentados (parâmetros "choice") */
#Segmented {{
    background: {BG_ELEV};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM}px;
}}
#Segmented QPushButton {{
    background: transparent;
    border: none;
    border-radius: 5px;
    padding: 4px 10px;
    color: {FG_MUTED};
}}
#Segmented QPushButton:checked {{ background: {ACCENT}; color: white; font-weight: 600; }}
#Segmented QPushButton:hover:!checked {{ color: {FG}; background: {BG_HOVER}; }}

/* interruptor (parâmetros "bool" e prévia automática) */
QCheckBox {{ spacing: 10px; color: {FG}; }}
QCheckBox::indicator {{
    width: 30px;
    height: 16px;
    border-radius: 9px;
    background: {BG_HOVER};
    border: 1px solid {BORDER_STRONG};
    image: url(none);
}}
QCheckBox::indicator:checked {{ background: {ACCENT}; border: 1px solid {ACCENT}; }}

/* ---------- abas de arquivos (estilo VS Code) ---------- */
#Editor {{
    background: {BG_TABS};
    border: 1px solid {BORDER};
    border-radius: {RADIUS}px;
}}
QTabWidget::pane {{ border: none; background: transparent; }}
QTabWidget::tab-bar {{ left: 0; }}
QTabWidget > QStackedWidget {{
    background: {BG_PANEL};
    border-bottom-left-radius: {RADIUS - 1}px;
    border-bottom-right-radius: {RADIUS - 1}px;
}}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: {BG_TABS};
    color: {FG_MUTED};
    height: 35px;
    padding: 0 4px 0 12px;
    margin: 0;
    border: none;
    border-right: 1px solid {BORDER};
    border-top: 1px solid transparent;
    min-width: 60px;
}}
QTabBar::tab:first {{ border-top-left-radius: {RADIUS - 1}px; }}
QTabBar::tab:selected {{
    background: {BG_PANEL};
    color: {FG};
    border-top: 1px solid {ACCENT};
}}
QTabBar::tab:hover:!selected {{ background: {BG_TAB_HOVER}; color: {FG}; }}
QTabBar QToolButton {{ background: {BG_TABS}; border: none; border-radius: 4px; }}
QTabBar QToolButton#TabClose {{ background: transparent; border: none; border-radius: 4px; padding: 0; }}
QTabBar QToolButton#TabClose:hover {{ background: {BORDER_STRONG}; }}
#NewTab {{
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 5px;
    margin: 0 6px 0 0;
}}
#NewTab:hover {{ background: {BG_HOVER}; }}

/* saídas do processo (segmentado) */
#OutputBar {{ background: {BG_PANEL}; border-bottom: 1px solid {BORDER}; }}
QTabBar#ResultTabs {{ background: transparent; }}
QTabBar#ResultTabs::tab {{
    background: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    margin: 0 4px 0 0;
    height: 26px;
    padding: 0 10px;
    min-width: 0;
    font-size: 12px;
    color: {FG_MUTED};
}}
QTabBar#ResultTabs::tab:selected {{ color: {FG}; border-bottom: 2px solid {ACCENT}; }}
QTabBar#ResultTabs::tab:hover:!selected {{ color: {FG}; }}

/* ---------- painéis de imagem ---------- */
#PaneHeader {{ color: {FG}; font-size: 12px; font-weight: 600; }}
#Pane {{
    background: {BG_CANVAS};
    border: 1px solid {BORDER};
    border-radius: {RADIUS_SM + 1}px;
}}
QGraphicsView {{ border: none; background: transparent; }}
#EmptyState {{ color: {FG_MUTED}; font-size: 13px; }}

QSplitter::handle {{ background: transparent; }}
QSplitter#MainSplit::handle:horizontal {{ width: {GAP}px; }}
QSplitter#PaneSplit::handle:horizontal {{ width: 8px; }}

QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 2px; }}
QScrollBar::handle {{ background: {BORDER_STRONG}; border-radius: 2px; min-height: 24px; min-width: 24px; }}
QScrollBar::handle:hover {{ background: {FG_DIM}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

/* ---------- aba nova ---------- */
#DropZone {{
    border: 2px dashed {BORDER_STRONG};
    border-radius: 16px;
    background: {BG_CANVAS};
}}
#DropZone[active="true"] {{
    border: 2px dashed {ACCENT};
    background: {ACCENT_SOFT};
}}
#WelcomeTitle {{ font-size: 30px; font-weight: 700; color: {FG}; }}
#DropIcon {{ background: {ACCENT_SOFT}; border-radius: 16px; }}
#Kbd {{
    background: {BG_ELEV};
    border: 1px solid {BORDER_STRONG};
    border-bottom: 2px solid {BORDER_STRONG};
    border-radius: 5px;
    color: {FG};
    padding: 1px 6px;
    font-size: 11px;
}}

/* ---------- menus ---------- */
QMenu {{
    background: {BG_ELEV};
    border: 1px solid {BORDER_STRONG};
    border-radius: 8px;
    padding: 5px;
}}
QMenu::item {{ padding: 6px 28px 6px 12px; border-radius: 5px; }}
QMenu::item:selected {{ background: {ACCENT_SOFT}; color: {ACCENT_TEXT}; }}
QMenu::separator {{ height: 1px; background: {BORDER_STRONG}; margin: 4px 6px; }}
"""


def apply_font(app) -> None:
    """Usa a primeira fonte moderna instalada (Inter, Segoe UI, Cantarell…) como fonte da aplicação."""
    from PySide6.QtGui import QFont, QFontDatabase

    instaladas = set(QFontDatabase.families())
    nome = next((f for f in FONT_FAMILIES if f in instaladas), None)
    fonte = QFont(nome) if nome else QFont(app.font())
    fonte.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    app.setFont(fonte)
