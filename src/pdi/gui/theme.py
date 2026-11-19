"""Tema escuro da interface, inspirado no VS Code: paleta de cores e folha de estilo Qt."""

# Paleta (nomes usados também nos widgets que pintam à mão)
BG = "#1e1e1e"          # área central
BG_SIDE = "#252526"     # barras laterais
BG_BAR = "#181818"      # barras de topo e de status
BG_INPUT = "#313131"
BORDER = "#2b2b2b"
FG = "#cccccc"
FG_MUTED = "#8b8b8b"
FG_DISABLED = "#5a5a5a"
ACCENT = "#0078d4"
ACCENT_HOVER = "#1a8ae8"
SELECTION = "#04395e"
HOVER = "#2a2d2e"
ERROR = "#f48771"
WARNING = "#cca700"

STYLESHEET = f"""
QWidget {{
    background: {BG};
    color: {FG};
    font-size: 13px;
}}
QToolTip {{
    background: {BG_SIDE};
    color: {FG};
    border: 1px solid {BORDER};
    padding: 4px;
}}

/* Barras de topo e de status */
#TopBar, #StatusBar {{
    background: {BG_BAR};
    border: none;
}}
#TopBar {{ border-bottom: 1px solid {BORDER}; }}
#StatusBar {{ border-top: 1px solid {BORDER}; }}
#TopBar QLabel, #StatusBar QLabel {{
    background: transparent;
    color: {FG_MUTED};
    font-size: 12px;
}}
#TopBar #AppName {{ color: {FG}; font-weight: 600; }}
#TopBar QToolButton {{
    background: transparent;
    border: none;
    color: {FG_MUTED};
    padding: 2px 8px;
    font-size: 12px;
}}
#TopBar QToolButton:hover {{ background: {HOVER}; color: {FG}; }}
#StatusBar #StatusAccent {{
    background: {ACCENT};
    color: white;
    padding: 0 8px;
}}

/* Barras laterais */
#LeftBar, #RightBar {{
    background: {BG_SIDE};
}}
#LeftBar QWidget, #RightBar QWidget {{
    background: {BG_SIDE};
}}
#SideTitle {{
    color: {FG_MUTED};
    font-size: 11px;
    font-weight: 600;
    padding: 8px 12px 4px 12px;
    letter-spacing: 1px;
}}
#SectionTitle {{
    color: {FG};
    font-size: 11px;
    font-weight: 600;
    padding-top: 10px;
}}
#OpTitle {{ font-size: 15px; font-weight: 600; }}
#Muted {{ color: {FG_MUTED}; font-size: 12px; }}
#Error {{ color: {ERROR}; font-size: 12px; }}
#Warning {{ color: {WARNING}; font-size: 12px; }}

QTreeWidget {{
    border: none;
    outline: none;
    background: {BG_SIDE};
}}
QTreeWidget::item {{
    height: 24px;
    padding-left: 2px;
}}
QTreeWidget::item:hover {{ background: {HOVER}; }}
QTreeWidget::item:selected {{
    background: {SELECTION};
    color: white;
}}
QTreeWidget::item:disabled {{ color: {FG_DISABLED}; }}

QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {BG_INPUT};
    border: 1px solid {BG_INPUT};
    border-radius: 2px;
    padding: 3px 6px;
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    width: 0;
    border: none;
}}
QComboBox QAbstractItemView {{
    background: {BG_SIDE};
    border: 1px solid {BORDER};
    selection-background-color: {SELECTION};
}}

QSlider::groove:horizontal {{
    height: 4px;
    background: {BG_INPUT};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {ACCENT};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {FG};
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}}
QSlider::handle:horizontal:hover {{ background: white; }}
QSlider::groove:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{ background: {BORDER}; }}

QPushButton {{
    background: {BG_INPUT};
    border: none;
    border-radius: 2px;
    padding: 6px 12px;
}}
QPushButton:hover {{ background: #3c3c3c; }}
QPushButton:disabled {{ color: {FG_DISABLED}; background: {BORDER}; }}
QPushButton#Primary {{
    background: {ACCENT};
    color: white;
}}
QPushButton#Primary:hover {{ background: {ACCENT_HOVER}; }}
QPushButton#Primary:disabled {{ background: {BORDER}; color: {FG_DISABLED}; }}

QCheckBox {{ background: transparent; }}
QCheckBox::indicator {{
    width: 14px;
    height: 14px;
    border: 1px solid {FG_MUTED};
    border-radius: 2px;
    background: {BG_INPUT};
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
}}

/* Abas de arquivos */
QTabWidget::pane {{ border: none; }}
QTabBar {{ background: {BG_SIDE}; }}
QTabBar::tab {{
    background: {BG_SIDE};
    color: {FG_MUTED};
    padding: 7px 10px 7px 12px;
    border: none;
    border-right: 1px solid {BORDER};
    min-width: 80px;
}}
QTabBar::tab:selected {{
    background: {BG};
    color: white;
    border-top: 1px solid {ACCENT};
}}
QTabBar::tab:hover:!selected {{ background: {HOVER}; }}
QTabBar::close-button {{ subcontrol-position: right; }}
QTabBar#ResultTabs {{ background: {BG}; }}
QTabBar#ResultTabs::tab {{
    background: {BG};
    padding: 6px 10px;
    min-width: 0;
    font-size: 12px;
    border: none;
    border-bottom: 1px solid transparent;
}}
QTabBar#ResultTabs::tab:selected {{
    color: white;
    border-top: none;
    border-bottom: 1px solid {ACCENT};
}}
#PaneHeaderRow {{ background: {BG}; border-bottom: 1px solid {BORDER}; }}
#TabClose {{
    background: transparent;
    border: none;
    color: {FG_MUTED};
    font-size: 15px;
    padding: 0 2px;
}}
#TabClose:hover {{ background: {HOVER}; color: white; border-radius: 3px; }}
#NewTab {{
    background: transparent;
    border: none;
    color: {FG_MUTED};
    font-size: 18px;
    padding: 0 10px;
}}
#NewTab:hover {{ background: {HOVER}; color: white; }}

QSplitter::handle {{ background: {BORDER}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}

QScrollArea {{ border: none; }}
QScrollBar:vertical {{ background: transparent; width: 10px; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle {{ background: #4f4f4f; min-height: 20px; min-width: 20px; }}
QScrollBar::handle:hover {{ background: #6b6b6b; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}

QGraphicsView {{ border: none; background: {BG}; }}
#PaneHeader {{
    background: transparent;
    color: {FG_MUTED};
    font-size: 11px;
    font-weight: 600;
    letter-spacing: 1px;
    padding: 6px 10px;
}}

#Welcome QLabel {{ background: transparent; }}
#DropZone {{
    border: 2px dashed #3c3c3c;
    border-radius: 8px;
    background: transparent;
}}
#DropZone[active="true"] {{
    border: 2px dashed {ACCENT};
    background: rgba(0, 120, 212, 0.08);
}}
#WelcomeTitle {{ font-size: 26px; font-weight: 300; color: {FG}; }}

QMenu {{
    background: {BG_SIDE};
    border: 1px solid {BORDER};
    padding: 4px 0;
}}
QMenu::item {{ padding: 5px 24px; }}
QMenu::item:selected {{ background: {SELECTION}; }}
QMenu::separator {{ height: 1px; background: {BORDER}; margin: 4px 0; }}
"""
