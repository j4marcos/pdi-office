"""Testes dos ruídos (`ops/noise.py`) e da mediana adaptativa (`ops/restoration.py`)."""

import numpy as np
import pytest

from pdi.ops.noise import gaussian_noise, pepper_noise, salt_noise, salt_pepper_noise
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


PLANA = np.full((256, 256), 128, np.uint8)
RUIDOS = [
    lambda img, seed=None: gaussian_noise(img, std=10.0, seed=seed),
    lambda img, seed=None: salt_noise(img, p=0.1, seed=seed),
    lambda img, seed=None: pepper_noise(img, p=0.1, seed=seed),
    lambda img, seed=None: salt_pepper_noise(img, ps=0.05, pp=0.1, seed=seed),
]


def _img(r):
    return r.images[0][1]


def test_gauss_estatistica():
    ruido = _img(gaussian_noise(PLANA, mean=0.0, std=10.0, seed=0)).astype(float) - 128
    assert abs(ruido.mean()) < 0.5
    assert abs(ruido.std() - 10) < 1


def test_sal_e_pimenta_fracao():
    sal = _img(salt_noise(PLANA, p=0.1, seed=0))
    pim = _img(pepper_noise(PLANA, p=0.1, seed=0))
    assert 0.09 < (sal == 255).mean() < 0.11
    assert 0.09 < (pim == 0).mean() < 0.11
    assert ((sal == 255) | (sal == 128)).all() and ((pim == 0) | (pim == 128)).all()


def test_sal_pimenta_fracoes():
    out = _img(salt_pepper_noise(PLANA, ps=0.05, pp=0.1, seed=0))
    assert abs((out == 255).mean() - 0.05) < 0.01
    assert abs((out == 0).mean() - 0.10) < 0.01


def test_ps_pp_maior_que_1():
    with pytest.raises(ValueError):
        salt_pepper_noise(PLANA, ps=0.7, pp=0.5)


@pytest.mark.parametrize("f", RUIDOS)
def test_seed_reprodutivel(f):
    assert np.array_equal(_img(f(PLANA, seed=3)), _img(f(PLANA, seed=3)))
    assert not np.array_equal(_img(f(PLANA, seed=3)), _img(f(PLANA, seed=4)))


@pytest.mark.parametrize("f", RUIDOS)
def test_ruido_nao_muta_entrada(f):
    img = PLANA.copy()
    f(img, seed=0)
    assert np.array_equal(img, PLANA)


@pytest.mark.parametrize("f", RUIDOS)
def test_ruido_rgb_shape_dtype(f):
    out = _img(f(np.full((16, 16, 3), 128, np.uint8), seed=0))
    assert out.shape == (16, 16, 3) and out.dtype == np.uint8


@pytest.mark.parametrize("smax", [1, 2, 4])
def test_adaptativa_smax_invalido(smax):
    with pytest.raises(ValueError):
        adaptive_median(np.zeros((5, 5), np.uint8), smax=smax)


def test_ps_pp_mensagem_mostra_soma_exata():
    with pytest.raises(ValueError, match="1.004"):
        salt_pepper_noise(PLANA, ps=0.504, pp=0.5)


def test_info_pixels_alterados_cinza():
    from pdi.ops.noise import pixels_alterados

    img = np.full((100, 100), 128, np.uint8)
    out = img.copy()
    out[:10, :] = 255  # 10% dos pixels
    assert pixels_alterados(img, out) == {"Pixels alterados": "10.00%"}
    assert pixels_alterados(img, img) == {"Pixels alterados": "0.00%"}


def test_info_rgb_conta_pixel_se_algum_canal_mudou():
    from pdi.ops.noise import pixels_alterados

    img = np.zeros((10, 10, 3), np.uint8)
    out = img.copy()
    out[0, :, 1] = 5  # só um canal em 10 de 100 pixels
    assert pixels_alterados(img, out) == {"Pixels alterados": "10.00%"}


@pytest.mark.parametrize("op_id", ["noise_gauss", "noise_salt", "noise_pepper", "noise_salt_pepper", "adaptive_median"])
def test_operacoes_preenchem_info(op_id):
    from pdi.core import registry

    img = np.random.default_rng(0).integers(0, 256, (32, 32), dtype=np.uint8)
    assert "Pixels alterados" in registry.get(op_id).run(img).info
