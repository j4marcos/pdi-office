"""Filtros espaciais: média gaussiana, mediana, mínimo, máximo, aguçamento,
Laplaciano e Sobel."""

import cv2
import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel, to_uint8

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


def sharpen(img: np.ndarray, k: float = 1.0, sigma: float = 1.0, ksize: int = 5) -> Result:
    """Máscara de aguçamento: img + k * (img - suavizada)."""
    mascara = img.astype(np.float64) - _gaussian(img, ksize, sigma)
    return Result(images=[
        ("Aguçada", to_uint8(img + k * mascara)),
        ("Máscara", to_uint8(mascara, normalize=True)),
    ])


def _laplacian_kernel(ksize: int, neighborhood: str) -> np.ndarray:
    """4-vizinhança = cruz de braço ksize//2; 8 = janela cheia. Soma sempre 0."""
    if neighborhood == "8":
        kernel = np.ones((ksize, ksize))
    else:
        kernel = np.zeros((ksize, ksize))
        kernel[ksize // 2, :] = 1
        kernel[:, ksize // 2] = 1
    kernel[ksize // 2, ksize // 2] = 0
    kernel[ksize // 2, ksize // 2] = -kernel.sum()
    return kernel


@per_channel
def _filter2d(img: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    return cv2.filter2D(img.astype(np.float64), cv2.CV_64F, kernel, borderType=cv2.BORDER_REFLECT)


def laplacian(img: np.ndarray, ksize: int = 3, neighborhood: str = "8") -> Result:
    """Realce por Laplaciano (centro negativo): realçada = img - Laplaciano."""
    lap = _filter2d(img, _laplacian_kernel(ksize, neighborhood))
    return Result(images=[
        ("Realçada", to_uint8(img - lap)),
        ("Laplaciano ajustado", to_uint8(lap, normalize=True)),
    ])


def sobel(img: np.ndarray) -> Result:
    """Gradiente de Sobel 3x3 (só cinza); Gx e Gy exibidos em módulo."""
    gx = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=3, borderType=cv2.BORDER_REFLECT)
    gy = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=3, borderType=cv2.BORDER_REFLECT)
    return Result(images=[
        ("Magnitude", to_uint8(np.hypot(gx, gy), normalize=True)),
        ("Gx", to_uint8(np.abs(gx), normalize=True)),
        ("Gy", to_uint8(np.abs(gy), normalize=True)),
    ])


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
register(Operation(
    id="sharpen", name="Máscara de aguçamento", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("k", "Ganho k", "float", 1.0, 0.0, 10.0, 0.1),
        Param("sigma", "Desvio padrão σ", "float", 1.0, 0.1, 20.0, 0.1),
        Param("ksize", "Tamanho da janela", "int", 5, 3, 31, 2, odd_only=True),
    ],
    run=sharpen))
register(Operation(
    id="laplacian", name="Realce por Laplaciano", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("ksize", "Tamanho da janela", "int", 3, 3, 5, 2, odd_only=True),
        Param("neighborhood", "Vizinhança", "choice", "8", choices=["4", "8"]),
    ],
    run=laplacian))
register(Operation(
    id="sobel", name="Gradiente de Sobel", category=CATEGORIA, supports={"gray"},
    params=[], run=sobel))
