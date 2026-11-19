"""Testes das transformações de intensidade: log, potência, limiarização, equalização e fatiamento (`ops/intensity.py`)."""

import numpy as np
import pytest

from pdi.core import registry
from pdi.ops.intensity import (
    C_LOG_PADRAO, 
    log_transform, 
    power_transform,
    _histograma_img,
    histogram_equalization,
    intensity_slicing,
    threshold,
)

def _img(shape=(16, 16)):
    return np.random.default_rng(0).integers(0, 256, shape, dtype=np.uint8)


def _saida(res):
    return res.images[0][1]


def test_log_padrao_mantem_extremos():
    img = np.array([[0, 255]], np.uint8)
    assert _saida(log_transform(img)).tolist() == [[0, 255]]


def test_log_ganho_muda_o_resultado():
    # o ganho c precisa ter efeito visível (normalizar o resultado o apagaria)
    img = _img()
    assert _saida(log_transform(img, c=10)).mean() < _saida(log_transform(img, c=C_LOG_PADRAO)).mean()


def test_log_expande_tons_escuros():
    img = np.array([[10]], np.uint8)
    assert _saida(log_transform(img))[0, 0] > 10


def test_log_formula():
    assert _saida(log_transform(np.array([[100]], np.uint8), c=20))[0, 0] == round(20 * np.log(101))


def test_potencia_identidade():
    img = _img()
    assert np.array_equal(_saida(power_transform(img, c=1, gamma=1)), img)


def test_potencia_gama_menor_clareia_e_maior_escurece():
    img = _img()
    assert _saida(power_transform(img, gamma=0.5)).mean() > img.mean() > _saida(power_transform(img, gamma=2)).mean()


def test_potencia_formula_e_extremos():
    out = _saida(power_transform(np.array([[0, 128, 255]], np.uint8), c=1, gamma=2))
    assert out.tolist() == [[0, round(255 * (128 / 255) ** 2), 255]]


def test_potencia_ganho_satura_em_255():
    assert _saida(power_transform(np.array([[200]], np.uint8), c=5, gamma=1))[0, 0] == 255


@pytest.mark.parametrize("f", [log_transform, power_transform])
def test_rgb_dtype_shape_e_entrada_intacta(f):
    img = _img((9, 11, 3))
    copia = img.copy()
    saida = _saida(f(img))
    assert saida.dtype == np.uint8 and saida.shape == img.shape and np.array_equal(img, copia)


def test_rgb_igual_canal_a_canal():
    img = _img((8, 8, 3))
    rgb = _saida(power_transform(img, gamma=0.6))
    for c in range(3):
        assert np.array_equal(rgb[..., c], _saida(power_transform(img[..., c], gamma=0.6)))


@pytest.mark.parametrize("f", [log_transform, power_transform])
def test_curva_em_plots(f):
    (titulo, curva), = f(_img()).plots
    x, y = curva["data"]
    assert curva["type"] == "curve" and len(x) == len(y) == 256 and y.dtype == np.uint8 and "Curva" in titulo


def test_parametros_invalidos():
    with pytest.raises(ValueError):
        log_transform(_img(), c=0)
    with pytest.raises(ValueError):
        power_transform(_img(), gamma=0)
    with pytest.raises(ValueError):
        power_transform(_img(), c=-1)


def test_registradas_em_cinza_e_rgb_com_os_parametros_do_enunciado():
    assert registry.get("log").supports == {"gray", "rgb"}
    assert [p.name for p in registry.get("log").params] == ["c"]
    assert [p.name for p in registry.get("power").params] == ["c", "gamma"]

@pytest.fixture
def gray():
    return np.random.default_rng(0).integers(0, 256, (48, 64), dtype=np.uint8)


@pytest.fixture
def pequena():
    return np.array([[0, 100], [200, 255]], dtype=np.uint8)


def imagem(result, i=0):
    return result.images[i][1]


def rotulos(result):
    return [r for r, _ in result.images]


# ---------------------------------------------------------------------------
# Histograma (auxiliar)
# ---------------------------------------------------------------------------
def test_histograma_formato_e_tipo(gray):
    h = _histograma_img(gray)
    assert h.shape == (200, 256)
    assert h.dtype == np.uint8


def test_histograma_marca_a_coluna_k(gray):
    h = _histograma_img(gray, marcar=77)
    assert np.all(h[:, 77] == 0)
    assert not np.all(h[:, 78] == 0)


def test_histograma_barra_mais_alta_ocupa_toda_a_altura_util():
    img = np.array([[10, 10, 10, 20]], dtype=np.uint8)
    h = _histograma_img(img)
    altura_10 = (h[:, 10] == 100).sum()
    altura_20 = (h[:, 20] == 100).sum()
    assert altura_10 == 199
    assert altura_20 < altura_10


# ---------------------------------------------------------------------------
# Limiarização
# ---------------------------------------------------------------------------
def test_limiar_valores_conhecidos(pequena):
    out = imagem(threshold(pequena, 100))
    np.testing.assert_array_equal(out, [[0, 255], [255, 255]])


def test_limiar_saida_e_binaria(gray):
    out = imagem(threshold(gray, 128))
    assert out.shape == gray.shape
    assert out.dtype == np.uint8
    assert set(np.unique(out)) <= {0, 255}


def test_limiar_zero_deixa_tudo_branco(gray):
    assert np.all(imagem(threshold(gray, 0)) == 255)


def test_limiar_255_so_deixa_branco_o_que_vale_255(gray):
    out = imagem(threshold(gray, 255))
    np.testing.assert_array_equal(out == 255, gray == 255)


def test_limiar_maior_nunca_aumenta_os_pixels_brancos(gray):
    brancos = [(imagem(threshold(gray, k)) == 255).sum() for k in (0, 64, 128, 192, 255)]
    assert brancos == sorted(brancos, reverse=True)


def test_limiar_retorna_binaria_e_histograma(gray):
    result = threshold(gray, 90)
    assert rotulos(result) == ["Binária", "Histograma (k marcado)"]
    assert np.all(imagem(result, 1)[:, 90] == 0)


def test_limiar_nao_altera_a_entrada(gray):
    copia = gray.copy()
    threshold(gray, 128)
    np.testing.assert_array_equal(gray, copia)


@pytest.mark.parametrize("k", [-1, 256])
def test_limiar_fora_da_faixa_levanta_erro(gray, k):
    with pytest.raises(ValueError, match="k"):
        threshold(gray, k)


# ---------------------------------------------------------------------------
# Equalização de histograma
# ---------------------------------------------------------------------------
def test_equalizacao_formato_e_tipo(gray):
    out = imagem(histogram_equalization(gray))
    assert out.shape == gray.shape
    assert out.dtype == np.uint8


def test_equalizacao_retorna_tres_imagens(gray):
    result = histogram_equalization(gray)
    assert rotulos(result) == ["Equalizada", "Histograma antes", "Histograma depois"]
    assert imagem(result, 1).shape == (200, 256)
    assert imagem(result, 2).shape == (200, 256)


def test_equalizacao_estica_imagem_de_baixo_contraste():
    rng = np.random.default_rng(3)
    img = rng.integers(100, 111, (40, 40), dtype=np.uint8)
    out = imagem(histogram_equalization(img))
    assert out.min() == 0
    assert out.max() == 255


def test_equalizacao_preserva_a_ordem_dos_niveis(gray):
    out = imagem(histogram_equalization(gray))
    niveis = np.unique(gray)
    mapeado = [out[gray == v][0] for v in niveis]
    assert mapeado == sorted(mapeado)


def test_equalizacao_cada_nivel_vai_para_um_unico_valor(gray):
    out = imagem(histogram_equalization(gray))
    for v in np.unique(gray):
        assert len(np.unique(out[gray == v])) == 1


def test_equalizacao_de_histograma_ja_uniforme_e_identidade():
    img = np.tile(np.arange(256, dtype=np.uint8), (4, 1))
    np.testing.assert_array_equal(imagem(histogram_equalization(img)), img)


def test_equalizacao_de_imagem_constante_nao_altera():
    img = np.full((16, 16), 77, dtype=np.uint8)
    np.testing.assert_array_equal(imagem(histogram_equalization(img)), img)


def test_equalizacao_nao_altera_a_entrada(gray):
    copia = gray.copy()
    histogram_equalization(gray)
    np.testing.assert_array_equal(gray, copia)


# ---------------------------------------------------------------------------
# Fatiamento por intensidade
# ---------------------------------------------------------------------------
def test_fatiamento_preservando_fundo(pequena):
    out = imagem(intensity_slicing(pequena, 90, 210, preservar_fundo=True))
    np.testing.assert_array_equal(out, [[0, 255], [255, 255]])


def test_fatiamento_preserva_valores_fora_da_faixa():
    img = np.array([[10, 50, 120, 200]], dtype=np.uint8)
    out = imagem(intensity_slicing(img, 100, 150, preservar_fundo=True))
    np.testing.assert_array_equal(out, [[10, 50, 255, 200]])


def test_fatiamento_zerando_fundo():
    img = np.array([[10, 50, 120, 200]], dtype=np.uint8)
    out = imagem(intensity_slicing(img, 100, 150, preservar_fundo=False))
    np.testing.assert_array_equal(out, [[0, 0, 255, 0]])


def test_fatiamento_limites_sao_inclusivos():
    img = np.array([[99, 100, 150, 151]], dtype=np.uint8)
    out = imagem(intensity_slicing(img, 100, 150, preservar_fundo=False))
    np.testing.assert_array_equal(out, [[0, 255, 255, 0]])


def test_fatiamento_com_a_igual_a_b_seleciona_um_nivel():
    img = np.array([[9, 10, 11]], dtype=np.uint8)
    out = imagem(intensity_slicing(img, 10, 10, preservar_fundo=False))
    np.testing.assert_array_equal(out, [[0, 255, 0]])


def test_fatiamento_faixa_total_deixa_tudo_branco(gray):
    out = imagem(intensity_slicing(gray, 0, 255, preservar_fundo=False))
    assert np.all(out == 255)


def test_fatiamento_formato_e_tipo(gray):
    result = intensity_slicing(gray, 50, 150)
    assert rotulos(result) == ["Resultado"]
    assert imagem(result).shape == gray.shape
    assert imagem(result).dtype == np.uint8


def test_fatiamento_nao_altera_a_entrada(gray):
    copia = gray.copy()
    intensity_slicing(gray, 50, 150, preservar_fundo=True)
    np.testing.assert_array_equal(gray, copia)


def test_fatiamento_a_maior_que_b_levanta_erro(gray):
    with pytest.raises(ValueError, match="A deve ser <= B"):
        intensity_slicing(gray, 200, 100)


@pytest.mark.parametrize("a,b", [(-1, 100), (0, 256)])
def test_fatiamento_fora_da_faixa_levanta_erro(gray, a, b):
    with pytest.raises(ValueError, match="entre 0 e 255"):
        intensity_slicing(gray, a, b)


# ---------------------------------------------------------------------------
# Parâmetros vindos da UI chegam como float
# ---------------------------------------------------------------------------
def test_parametros_float_da_ui(gray):
    np.testing.assert_array_equal(imagem(threshold(gray, 128.0)), imagem(threshold(gray, 128)))
    np.testing.assert_array_equal(
        imagem(intensity_slicing(gray, 50.0, 150.0, 0.0)),
        imagem(intensity_slicing(gray, 50, 150, False)),
    )