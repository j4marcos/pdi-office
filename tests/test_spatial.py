"""Testes dos filtros espaciais (`ops/spatial.py`)."""

import numpy as np
import pytest

from pdi.core import registry
from pdi.ops.spatial import (
    _laplacian_kernel,
    gaussian_blur,
    laplacian,
    max_filter,
    median_filter,
    min_filter,
    sharpen,
    sobel,
)

FILTROS = [gaussian_blur, median_filter, min_filter, max_filter, sharpen, laplacian]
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


def test_sharpen_k0_identidade():
    img = _ruido()
    assert np.array_equal(sharpen(img, k=0).images[0][1], img)


def test_sharpen_aumenta_contraste_borda():
    img = np.tile(np.linspace(100, 150, 16).astype(np.uint8), (8, 1))
    out = sharpen(img, k=1.0, sigma=1.0, ksize=5).images[0][1]
    assert int(out.max()) - int(out.min()) > int(img.max()) - int(img.min())


def test_laplacian_constante_e_zero():
    img = np.full((16, 16), 50, np.uint8)
    realcada, ajustado = [im for _, im in laplacian(img).images]
    assert np.array_equal(realcada, img)
    assert not ajustado.any()


def test_laplacian_kernels():
    assert np.array_equal(_laplacian_kernel(3, "4"), [[0, 1, 0], [1, -4, 1], [0, 1, 0]])
    assert np.array_equal(_laplacian_kernel(3, "8"), [[1, 1, 1], [1, -8, 1], [1, 1, 1]])
    for n in (3, 5):
        for viz in ("4", "8"):
            assert np.isclose(_laplacian_kernel(n, viz).sum(), 0)


def test_laplacian_rgb_shapes():
    out = laplacian(_ruido((16, 16, 3)), ksize=5, neighborhood="4")
    assert all(im.shape == (16, 16, 3) and im.dtype == np.uint8 for _, im in out.images)


def test_sobel_constante_zero():
    mag = sobel(np.full((16, 16), 90, np.uint8)).images[0][1]
    assert not mag.any()


def test_sobel_borda_vertical():
    img = np.zeros((16, 16), np.uint8)
    img[:, 8:] = 255
    mag, gx, gy = [im for _, im in sobel(img).images]
    assert gx.max() == 255 and not gy.any()
    assert mag[:, 7:9].min() > 0 and not mag[:, :6].any()


def test_sobel_so_cinza():
    import pdi.ops.spatial  # noqa: F401  (garante o register)

    assert registry.get("sobel").supports == {"gray"}


def test_sobel_entrada_nao_mutada():
    img = _ruido()
    antes = img.copy()
    sobel(img)
    assert np.array_equal(img, antes)


def test_laplacian_ksize_maior_que_imagem():
    out = laplacian(_ruido((4, 4)), ksize=5).images[0][1]
    assert out.shape == (4, 4)


def test_median_borda_reflect():
    from numpy.lib.stride_tricks import sliding_window_view

    img = _ruido((8, 8))
    ref = np.median(
        sliding_window_view(np.pad(img, 2, mode="symmetric"), (5, 5)), axis=(2, 3)
    ).astype(np.uint8)
    assert np.array_equal(median_filter(img, ksize=5).images[0][1], ref)


def test_sobel_rejeita_rgb():
    with pytest.raises(ValueError):
        sobel(_ruido((8, 8, 3)))


@pytest.mark.parametrize("ksize", [3, 5, 7])
def test_sobel_ksize_borda_vertical(ksize):
    img = np.zeros((16, 16), np.uint8)
    img[:, 8:] = 255
    mag, gx, gy = [im for _, im in sobel(img, ksize=ksize).images]
    assert gx.max() == 255 and not gy.any()


def test_sobel_ksize_muda_resultado():
    img = _ruido((32, 32))
    m3 = sobel(img, ksize=3).images[0][1]
    m7 = sobel(img, ksize=7).images[0][1]
    assert not np.array_equal(m3, m7)


@pytest.mark.parametrize("op_id", ["laplacian", "sobel"])
def test_janela_ate_31(op_id):
    op = registry.get(op_id)
    ks = next(p for p in op.params if p.name == "ksize")
    assert (ks.min, ks.max, ks.odd_only) == (3, 31, True)
    img = _ruido((40, 40))
    for k in (3, 15, 31):
        out = op.run(img, ksize=k)
        assert all(im.shape == img.shape and im.dtype == np.uint8 for _, im in out.images)


def test_laplacian_janela_grande_nao_satura():
    # kernel normalizado (centro -4/-8): sem isso, ksize=31 deixava ~99% (viz. 8) e ~76% (viz. 4) saturados
    from pathlib import Path

    import cv2

    caminho = Path(__file__).parent.parent / "samples" / "TESTE_FORMAS.png"
    img = cv2.imdecode(np.fromfile(str(caminho), np.uint8), cv2.IMREAD_GRAYSCALE)
    for viz, limite in (("4", 0.25), ("8", 0.5)):
        realcada = laplacian(img, ksize=31, neighborhood=viz).images[0][1]
        assert np.mean((realcada == 0) | (realcada == 255)) < limite
