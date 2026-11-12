"""Filtros espaciais: média gaussiana, mediana, mínimo e máximo."""

import cv2
import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel

CATEGORIA = "Filtros espaciais"
KSIZE = Param("ksize", "Tamanho da janela", "int", 3, 3, 31, 2, odd_only=True)


@per_channel
def _gaussian(img: np.ndarray, ksize: int, sigma: float) -> np.ndarray:
    return cv2.GaussianBlur(img, (ksize, ksize), sigma, borderType=cv2.BORDER_REFLECT)


@per_channel
def _median(img: np.ndarray, ksize: int) -> np.ndarray:
    # medianBlur do OpenCV usa borda replicada (não aceita BORDER_REFLECT).
    return cv2.medianBlur(img, ksize)


@per_channel
def _min(img: np.ndarray, ksize: int) -> np.ndarray:
    kernel = np.ones((ksize, ksize), np.uint8)
    return cv2.erode(img, kernel, borderType=cv2.BORDER_REFLECT)


@per_channel
def _max(img: np.ndarray, ksize: int) -> np.ndarray:
    kernel = np.ones((ksize, ksize), np.uint8)
    return cv2.dilate(img, kernel, borderType=cv2.BORDER_REFLECT)


def gaussian_blur(img: np.ndarray, ksize: int = 5, sigma: float = 1.0) -> Result:
    return Result(images=[("Resultado", _gaussian(img, ksize, sigma))])


def median_filter(img: np.ndarray, ksize: int = 3) -> Result:
    return Result(images=[("Resultado", _median(img, ksize))])


def min_filter(img: np.ndarray, ksize: int = 3) -> Result:
    return Result(images=[("Resultado", _min(img, ksize))])


def max_filter(img: np.ndarray, ksize: int = 3) -> Result:
    return Result(images=[("Resultado", _max(img, ksize))])


_AMBOS = {"gray", "rgb"}

register(Operation(
    id="gauss_blur", name="Média gaussiana", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("sigma", "Desvio padrão σ", "float", 1.0, 0.1, 20.0, 0.1),
        Param("ksize", "Tamanho da janela", "int", 5, 3, 31, 2, odd_only=True),
    ],
    run=gaussian_blur))
register(Operation(
    id="median", name="Mediana", category=CATEGORIA, supports=_AMBOS,
    params=[KSIZE], run=median_filter))
register(Operation(
    id="min", name="Mínimo", category=CATEGORIA, supports=_AMBOS,
    params=[KSIZE], run=min_filter))
register(Operation(
    id="max", name="Máximo", category=CATEGORIA, supports=_AMBOS,
    params=[KSIZE], run=max_filter))
