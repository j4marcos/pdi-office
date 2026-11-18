import numpy as np
import pytest

from pdi.core import registry
from pdi.ops.intensity import C_LOG_PADRAO, log_transform, power_transform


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
