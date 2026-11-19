"""Testes das decomposições RGB e HSV (`ops/color.py`)."""

import cv2
import numpy as np

from pdi.core import registry
from pdi.ops.color import hsv_decomposition, rgb_decomposition


def _rgb():
    return np.random.default_rng(0).integers(0, 256, (20, 30, 3), dtype=np.uint8)


def test_rgb_devolve_os_tres_canais_em_cinza():
    img = _rgb()
    res = rgb_decomposition(img)
    assert [t for t, _ in res.images] == ["R", "G", "B"]
    for i, (_, canal) in enumerate(res.images):
        assert canal.shape == (20, 30) and canal.dtype == np.uint8
        assert np.array_equal(canal, img[..., i])


def test_rgb_nao_altera_a_entrada():
    img = _rgb()
    copia = img.copy()
    rgb_decomposition(img)
    assert np.array_equal(img, copia)


def test_hsv_cores_puras():
    # vermelho, verde, azul, branco (RGB)
    img = np.array([[[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 255]]], np.uint8)
    h, s, v = [im[0] for _, im in hsv_decomposition(img).images]
    assert h.tolist() == [0, 85, 171, 0]     # 0°, 120°, 240° -> 0, 60, 120 (OpenCV) -> *255/179
    assert s.tolist() == [255, 255, 255, 0]
    assert v.tolist() == [255, 255, 255, 255]


def test_hsv_h_reescalado_para_0_255():
    img = np.array([[[255, 0, 5]]], np.uint8)  # H quase 360°: 179 no OpenCV, 255 depois de reescalar
    assert cv2.cvtColor(img, cv2.COLOR_RGB2HSV)[0, 0, 0] == 179
    h = hsv_decomposition(img).images[0][1]
    assert h.dtype == np.uint8 and h[0, 0] == 255


def test_so_rgb_e_registradas():
    for op_id in ("rgb_decomp", "hsv_decomp"):
        op = registry.get(op_id)
        assert op.supports == {"rgb"} and op.params == []
