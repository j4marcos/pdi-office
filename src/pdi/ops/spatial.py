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
    # medianBlur só replica a borda; refletimos antes e cortamos depois.
    p = ksize // 2
    return cv2.medianBlur(np.pad(img, p, mode="symmetric"), ksize)[p:-p, p:-p]


@per_channel
def _min(img: np.ndarray, ksize: int) -> np.ndarray:
    kernel = np.ones((ksize, ksize), np.uint8)
    return cv2.erode(img, kernel, borderType=cv2.BORDER_REFLECT)


@per_channel
def _max(img: np.ndarray, ksize: int) -> np.ndarray:
    kernel = np.ones((ksize, ksize), np.uint8)
    return cv2.dilate(img, kernel, borderType=cv2.BORDER_REFLECT)


def gaussian_blur(img: np.ndarray, ksize: int = 5, sigma: float = 1.0) -> Result:
    """Média gaussiana.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ksize: Tamanho (ímpar) da janela.
        sigma: Desvio padrão da gaussiana.

    Returns:
        Result com a imagem suavizada.
    """
    return Result(images=[("Resultado", _gaussian(img, ksize, sigma))])


def median_filter(img: np.ndarray, ksize: int = 3) -> Result:
    """Filtro de mediana.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ksize: Tamanho (ímpar) da janela.

    Returns:
        Result com a imagem filtrada.
    """
    return Result(images=[("Resultado", _median(img, ksize))])


def min_filter(img: np.ndarray, ksize: int = 3) -> Result:
    """Filtro de mínimo (erosão com janela retangular).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ksize: Tamanho (ímpar) da janela.

    Returns:
        Result com a imagem filtrada.
    """
    return Result(images=[("Resultado", _min(img, ksize))])


def max_filter(img: np.ndarray, ksize: int = 3) -> Result:
    """Filtro de máximo (dilatação com janela retangular).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ksize: Tamanho (ímpar) da janela.

    Returns:
        Result com a imagem filtrada.
    """
    return Result(images=[("Resultado", _max(img, ksize))])


def sharpen(img: np.ndarray, k: float = 1.0, sigma: float = 1.0, ksize: int = 5) -> Result:
    """Máscara de aguçamento: ``img + k * (img - suavizada)``.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        k: Ganho do aguçamento (0 devolve a imagem original).
        sigma: Desvio padrão da gaussiana que gera a versão suavizada.
        ksize: Tamanho (ímpar) da janela gaussiana.

    Returns:
        Result com "Aguçada" e "Máscara" (img - suavizada, normalizada).
    """
    mascara = img.astype(np.float64) - _gaussian(img, ksize, sigma)
    return Result(images=[
        ("Aguçada", to_uint8(img + k * mascara)),
        ("Máscara", to_uint8(mascara, normalize=True)),
    ])


def _laplacian_kernel(ksize: int, neighborhood: str) -> np.ndarray:
    """Monta o kernel do Laplaciano (centro -4 ou -8, soma 0, para qualquer ``ksize``).

    Args:
        ksize: Tamanho (ímpar) do kernel.
        neighborhood: ``"4"`` (cruz de braço ``ksize // 2``) ou ``"8"`` (janela cheia).

    Returns:
        Kernel float64 de shape (ksize, ksize).
    """
    if neighborhood == "8":
        kernel = np.ones((ksize, ksize))
    else:
        kernel = np.zeros((ksize, ksize))
        kernel[ksize // 2, :] = 1
        kernel[:, ksize // 2] = 1
    kernel[ksize // 2, ksize // 2] = 0
    # Escala para o centro valer -8 (vizinhança 8) ou -4 (vizinhança 4) em qualquer
    # ksize; sem isso a imagem realçada satura em janelas grandes.
    kernel *= int(neighborhood) / kernel.sum()
    kernel[ksize // 2, ksize // 2] = -int(neighborhood)
    return kernel


@per_channel
def _filter2d(img: np.ndarray, kernel: np.ndarray) -> np.ndarray:
    return cv2.filter2D(img.astype(np.float64), cv2.CV_64F, kernel, borderType=cv2.BORDER_REFLECT)


def laplacian(img: np.ndarray, ksize: int = 3, neighborhood: str = "8") -> Result:
    """Realce por Laplaciano: ``realçada = img - Laplaciano``.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ksize: Tamanho (ímpar) do kernel, de 3 a 31.
        neighborhood: ``"4"`` ou ``"8"`` vizinhos.

    Returns:
        Result com "Realçada" e "Laplaciano ajustado" (normalizado para 0-255).
    """
    lap = _filter2d(img, _laplacian_kernel(ksize, neighborhood))
    return Result(images=[
        ("Realçada", to_uint8(img - lap)),
        ("Laplaciano ajustado", to_uint8(lap, normalize=True)),
    ])


def sobel(img: np.ndarray, ksize: int = 3) -> Result:
    """Gradiente de Sobel.

    Args:
        img: Imagem uint8 cinza (H, W).
        ksize: Tamanho (ímpar) da janela, de 3 a 31.

    Returns:
        Result com "Magnitude", "Gx" e "Gy" (Gx e Gy em módulo, cada um normalizado).

    Raises:
        ValueError: Se a imagem não for cinza (H, W).
    """
    if img.ndim != 2:
        raise ValueError("Sobel só se aplica a imagens cinza")
    gx = cv2.Sobel(img, cv2.CV_64F, 1, 0, ksize=ksize, borderType=cv2.BORDER_REFLECT)
    gy = cv2.Sobel(img, cv2.CV_64F, 0, 1, ksize=ksize, borderType=cv2.BORDER_REFLECT)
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
        Param("ksize", "Tamanho da janela", "int", 3, 3, 31, 2, odd_only=True),
        Param("neighborhood", "Vizinhança", "choice", "8", choices=["4", "8"]),
    ],
    run=laplacian))
register(Operation(
    id="sobel", name="Gradiente de Sobel", category=CATEGORIA, supports={"gray"},
    params=[KSIZE], run=sobel))
