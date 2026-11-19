"""Testes da interface: conversão para QImage, controles de parâmetro, abas, prévia, aplicar, desfazer, exportar e soltar arquivos (`gui/`)."""

import pkgutil

import numpy as np
import pytest
from PySide6.QtCore import QMimeData, QPointF, Qt, QUrl
from PySide6.QtGui import QDropEvent

import pdi.ops
from pdi.core import image_io, registry
from pdi.core.types import Param
from pdi.gui.app import MODULOS_OPS, load_operations
from pdi.gui.image_view import pixel_text, to_qimage
from pdi.gui.main_window import MainWindow, step_label
from pdi.gui.param_panel import ParamControl

load_operations()



@pytest.fixture
def win(app):
    w = MainWindow()
    w.resize(1200, 800)
    w.show()
    yield w
    for t in w.image_tabs():
        t.steps.clear()  # evita a confirmação ao fechar
    w.close()
    w.deleteLater()


@pytest.fixture
def pngs(tmp_path):
    rng = np.random.default_rng(0)
    cinza = rng.integers(0, 256, (40, 60), dtype=np.uint8)
    rgb = rng.integers(0, 256, (30, 20, 3), dtype=np.uint8)
    return image_io.save_image(tmp_path / "cinza.png", cinza), image_io.save_image(tmp_path / "cor.png", rgb)


def test_to_qimage_preserva_pixels():
    rgb = np.zeros((3, 5, 3), np.uint8)
    rgb[1, 2] = (10, 20, 30)
    q = to_qimage(rgb)
    assert (q.width(), q.height()) == (5, 3)
    c = q.pixelColor(2, 1)
    assert (c.red(), c.green(), c.blue()) == (10, 20, 30)
    assert to_qimage(np.full((4, 7), 99, np.uint8)).pixelColor(6, 3).red() == 99
    assert pixel_text(rgb, 2, 1) == "R 10  G 20  B 30"


def test_param_control_impar_e_tipos(app):
    c = ParamControl(Param("ksize", "Janela", "int", 3, 3, 31, 2, odd_only=True))
    c.set_value(8)
    assert c.value() == 9 and isinstance(c.value(), int)
    f = ParamControl(Param("sigma", "σ", "float", 1.0, 0.1, 20.0, 0.1))
    f.set_value(2.5)
    assert f.value() == pytest.approx(2.5) and isinstance(f.value(), float)
    ch = ParamControl(Param("neighborhood", "Viz.", "choice", "8", choices=["4", "8"]))
    assert ch.value() == "8"


def test_lista_agrupa_todas_as_operacoes(win):
    ops = registry.all_ops()
    assert sum(g.childCount() for g in win.op_list._grupos.values()) == len(ops)
    assert set(win.op_list._grupos) == {op.category for op in ops}


def test_abrir_desabilita_operacoes_pelo_tipo(win, pngs):
    cinza, cor = pngs
    win.open_files([cinza])
    assert win.current_tab().kind == "gray"
    assert not win.op_list.is_enabled("rgb_decomp") and win.op_list.is_enabled("sobel")
    win.open_files([cor])
    assert len(win.image_tabs()) == 2  # a aba "Nova aba" foi substituída pela primeira imagem
    assert win.op_list.is_enabled("rgb_decomp") and not win.op_list.is_enabled("sobel")
    assert "RGB" in win.st_tipo.text() and "20 × 30" in win.st_dim.text()
    win.open_files([cinza])  # já aberto: só foca
    assert len(win.image_tabs()) == 2 and win.current_tab().path == cinza


def test_previa_aplicar_desfazer_exportar(win, pngs, tmp_path):
    cinza, _ = pngs
    win.open_files([cinza])
    win.op_list.select("median")
    assert win.wait_idle()
    tab = win.current_tab()
    esperado = registry.get("median").run(tab.original, **win.panel.params()).images[0][1]
    assert np.array_equal(tab.preview_image()[1], esperado)
    assert "Tempo de execução" in win.panel._info.text()

    win.apply()
    assert np.array_equal(tab.current, esperado) and len(tab.steps) == 1
    assert tab.steps[0].label == "Mediana (ksize=3)"
    assert win.tabs.tabText(win.tabs.currentIndex()).startswith("●")
    assert win.wait_idle()  # a prévia recalcula sobre a nova base

    saida = win.export_to(tmp_path / "saida", tab.current)
    assert saida.name == "saida.png"
    assert np.array_equal(image_io.load_image(saida)[0], esperado)

    win.undo()
    assert not tab.steps and tab.current is tab.original


def test_mudar_parametro_recalcula(win, pngs):
    cinza, _ = pngs
    win.open_files([cinza])
    win.op_list.select("gauss_blur")
    assert win.wait_idle()
    win.panel._controles[1].set_value(9)  # ksize
    assert win.wait_idle()
    assert win.current_tab().result_params["ksize"] == 9


def test_erro_da_operacao_aparece_sem_derrubar(win, pngs):
    cinza, _ = pngs
    win.open_files([cinza])
    win.op_list.select("noise_salt_pepper")
    assert win.wait_idle()
    for c in win.panel._controles:
        c.set_value(0.9)  # Ps + Pp > 1
    assert win.wait_idle()
    assert win.current_tab().result is None
    assert win.panel._status.text()
    assert not win.panel._btn_aplicar.isEnabled()


def test_decomposicao_aplicada_vira_cinza(win, pngs):
    _, cor = pngs
    win.open_files([cor])
    win.op_list.select("rgb_decomp")
    assert win.wait_idle()
    win.apply()
    assert win.current_tab().kind == "gray"
    assert not win.op_list.is_enabled("rgb_decomp")


def test_soltar_arquivo_abre_aba(win, pngs):
    cinza, cor = pngs
    mime = QMimeData()
    mime.setUrls([QUrl.fromLocalFile(str(cinza)), QUrl.fromLocalFile(str(cor))])
    ev = QDropEvent(QPointF(10, 10), Qt.DropAction.CopyAction, mime, Qt.MouseButton.NoButton, Qt.KeyboardModifier.NoModifier)
    win.eventFilter(win.tabs, ev)
    assert [t.path.name for t in win.image_tabs()] == ["cinza.png", "cor.png"]


def test_step_label_formata_floats():
    op = registry.get("power")
    assert step_label(op, {"c": 1.0, "gamma": 0.4}) == "Transformação de potência (c=1, gamma=0.4)"
    assert step_label(registry.get("rgb_decomp"), {}) == "Decomposição RGB"


def test_lista_de_modulos_do_executavel_cobre_ops():
    assert set(MODULOS_OPS) == {m.name for m in pkgutil.iter_modules(pdi.ops.__path__)}
