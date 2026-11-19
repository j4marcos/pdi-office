"""Testes dos utilitários `to_uint8`, `per_channel` e `image_kind` (`core/utils.py`)."""

import numpy as np
import pytest

from pdi.core.utils import image_kind, per_channel, to_uint8


def test_to_uint8_clip():
    out = to_uint8(np.array([-5.0, 3.4, 300.0]))
    assert out.dtype == np.uint8
    assert out.tolist() == [0, 3, 255]


def test_to_uint8_normalize():
    out = to_uint8(np.array([2.0, 4.0, 6.0]), normalize=True)
    assert out.dtype == np.uint8
    assert np.allclose(out, [0, 128, 255], atol=1)


def test_to_uint8_normalize_constante():
    out = to_uint8(np.full((4, 4), 7.0), normalize=True)
    assert out.dtype == np.uint8
    assert not out.any()


def test_per_channel_rgb_e_cinza():
    f = per_channel(lambda ch: 255 - ch)
    rgb = np.random.default_rng(0).integers(0, 256, (4, 4, 3), dtype=np.uint8)
    assert np.array_equal(f(rgb), 255 - rgb)
    gray = rgb[..., 0]
    assert np.array_equal(f(gray), 255 - gray)


def test_per_channel_kwargs():
    f = per_channel(lambda ch, k=1: ch * k)
    rgb = np.ones((2, 2, 3), dtype=np.uint8)
    assert np.array_equal(f(rgb, k=2), rgb * 2)


def test_image_kind():
    assert image_kind(np.zeros((4, 4), np.uint8)) == "gray"
    assert image_kind(np.zeros((4, 4, 3), np.uint8)) == "rgb"
    with pytest.raises(ValueError):
        image_kind(np.zeros((4, 4, 4), np.uint8))
