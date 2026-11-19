"""Testes dos filtros Gauss e Butterworth no domínio da frequência (`ops/frequency.py`)."""

import numpy as np
import pytest

from pdi.core import registry
from pdi.ops import frequency
from pdi.ops.frequency import (
    _mascara,
    butterworth_highpass,
    butterworth_lowpass,
    gaussian_highpass,
    gaussian_lowpass,
)

PB = [gaussian_lowpass, butterworth_lowpass]
PA = [gaussian_highpass, butterworth_highpass]


def _formas(shape=(64, 64)):
    img = np.zeros(shape, np.uint8)
    img[16:48, 16:48] = 200
    return img


def _saida(res):
    return res.images[0][1]


def test_quatro_operacoes_registradas_gray_e_rgb():
    for op_id in ("freq_gauss_pb", "freq_gauss_pa", "freq_butter_pb", "freq_butter_pa"):
        assert registry.get(op_id).supports == {"gray", "rgb"}


@pytest.mark.parametrize("f", PB)
def test_passa_baixa_d0_enorme_devolve_a_imagem(f):
    img = _formas()
    assert np.abs(_saida(f(img, d0=1e6)).astype(int) - img).max() <= 1


@pytest.mark.parametrize("familia", ["gauss", "butter"])
def test_mascaras_pb_mais_pa_igual_a_1(familia):
    soma = _mascara((32, 32), familia, "baixa", 10, 2) + _mascara((32, 32), familia, "alta", 10, 2)
    assert np.allclose(soma, 1)


@pytest.mark.parametrize("f", PA)
def test_passa_alta_nao_sai_preto(f):
    # sem normalizar, a metade negativa era cortada e a média ficava ~5/255
    saida = _saida(f(_formas(), d0=5))
    assert saida.max() == 255 and saida.mean() > 20


def test_sem_wraparound_nas_bordas():
    img = np.zeros((64, 64), np.uint8)
    img[:, :4] = 255  # faixa só na borda esquerda
    saida = _saida(gaussian_lowpass(img, d0=5))
    assert saida[:, -4:].mean() < 20  # sem padding a coluna da direita herdava ~83


@pytest.mark.parametrize("f", PB)
def test_rgb_igual_ao_canal_cinza_no_passa_baixa(f):
    # (passa-alta normaliza depois de juntar os canais, então não vale a comparação)
    rng = np.random.default_rng(0)
    img = rng.integers(0, 256, (24, 31, 3), dtype=np.uint8)
    rgb = _saida(f(img, d0=8))
    for c in range(3):
        assert np.array_equal(rgb[..., c], _saida(f(img[..., c], d0=8)))


@pytest.mark.parametrize("f", PB + PA)
@pytest.mark.parametrize("shape", [(33, 21), (1, 1), (5, 40, 3)])
def test_dtype_shape_e_entrada_intacta(f, shape):
    img = np.random.default_rng(1).integers(0, 256, shape, dtype=np.uint8)
    copia = img.copy()
    saida = _saida(f(img, d0=4))
    assert saida.dtype == np.uint8 and saida.shape == img.shape
    assert np.array_equal(img, copia)


@pytest.mark.parametrize("f", PB + PA)
def test_plots_espectro_e_mascara(f):
    res = f(_formas(), d0=10)
    assert len(res.images) == 1
    assert [t for t, _ in res.plots] == ["Espectro |F|", "Filtro H(u, v)", "Espectro filtrado |F·H|"]
    assert all(d["type"] == "image" and d["data"].dtype == np.uint8 for _, d in res.plots)


@pytest.mark.parametrize("f", PB + PA)
def test_d0_invalido(f):
    with pytest.raises(ValueError):
        f(_formas(), d0=0)


def test_butterworth_ordem_invalida():
    with pytest.raises(ValueError):
        butterworth_lowpass(_formas(), d0=10, n=0)


def test_butterworth_ordem_maior_transicao_mais_abrupta():
    suave = _mascara((64, 64), "butter", "baixa", 10, 1)
    abrupta = _mascara((64, 64), "butter", "baixa", 10, 8)
    assert abrupta[32, 32 + 5] > suave[32, 32 + 5] and abrupta[32, 32 + 20] < suave[32, 32 + 20]
