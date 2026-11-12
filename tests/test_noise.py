import numpy as np
import pytest

from pdi.ops.restoration import adaptive_median


def _sal_pimenta(img, densidade, seed=1):
    r = np.random.default_rng(seed).random(img.shape)
    sujo = img.copy()
    sujo[r < densidade / 2] = 0
    sujo[r > 1 - densidade / 2] = 255
    return sujo


def _saida(img, **kw):
    return adaptive_median(img, **kw).images[0][1]


def test_adaptativa_sem_ruido_devolve_igual():
    img = np.tile(np.linspace(10, 240, 64).astype(np.uint8), (64, 1))
    # nas colunas de borda o reflect empata o pixel com zmin/zmax e ele é substituído
    assert np.array_equal(_saida(img)[:, 1:-1], img[:, 1:-1])


def test_adaptativa_remove_sal_pimenta():
    img = np.full((64, 64), 128, np.uint8)
    out = _saida(_sal_pimenta(img, 0.2), smax=7)
    assert np.abs(out.astype(int) - img).mean() < 3


def test_adaptativa_smax3():
    img = _sal_pimenta(np.full((16, 16), 100, np.uint8), 0.1)
    assert _saida(img, smax=3).shape == (16, 16)


def test_adaptativa_janela_maior_que_imagem():
    img = _sal_pimenta(np.full((8, 8), 100, np.uint8), 0.1)
    assert _saida(img, smax=31).shape == (8, 8)


def test_adaptativa_entrada_nao_mutada():
    img = _sal_pimenta(np.full((16, 16), 100, np.uint8), 0.1)
    antes = img.copy()
    _saida(img)
    assert np.array_equal(img, antes)


def test_adaptativa_rgb_shape():
    img = _sal_pimenta(np.full((16, 16, 3), 100, np.uint8), 0.1)
    out = _saida(img)
    assert out.shape == (16, 16, 3) and out.dtype == np.uint8
