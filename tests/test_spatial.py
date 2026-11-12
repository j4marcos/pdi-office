import numpy as np
import pytest

from pdi.ops.spatial import gaussian_blur, max_filter, median_filter, min_filter

FILTROS = [gaussian_blur, median_filter, min_filter, max_filter]
RNG = np.random.default_rng(0)


def _ruido(shape=(32, 32)):
    return RNG.integers(0, 256, shape, dtype=np.uint8)


def test_median_remove_sal_pimenta():
    img = np.full((64, 64), 128, np.uint8)
    r = np.random.default_rng(1).random(img.shape)
    sujo = img.copy()
    sujo[r < 0.025] = 0
    sujo[r > 0.975] = 255
    out = median_filter(sujo, ksize=3).images[0][1]
    assert np.abs(out.astype(int) - img).mean() < 2


def test_min_max_ordem():
    img = _ruido()
    mn = min_filter(img, ksize=3).images[0][1]
    mx = max_filter(img, ksize=3).images[0][1]
    assert (mn <= img).all() and (img <= mx).all()


def test_gauss_sigma_suaviza():
    img = _ruido()
    out = gaussian_blur(img, ksize=5, sigma=1.5).images[0][1]
    assert out.std() < img.std()


@pytest.mark.parametrize("f", FILTROS)
def test_rgb_shape_e_dtype(f):
    img = _ruido((16, 16, 3))
    out = f(img).images[0][1]
    assert out.shape == (16, 16, 3) and out.dtype == np.uint8


@pytest.mark.parametrize("f", FILTROS)
def test_entrada_nao_mutada(f):
    img = _ruido()
    antes = img.copy()
    f(img)
    assert np.array_equal(img, antes)


@pytest.mark.parametrize("f", FILTROS)
def test_ksize_maior_que_imagem(f):
    out = f(_ruido((8, 8)), ksize=31).images[0][1]
    assert out.shape == (8, 8)
