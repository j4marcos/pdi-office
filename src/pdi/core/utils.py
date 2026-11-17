"""Utilitários compartilhados pelas operações (conversão, canais, tipo de imagem)."""

from functools import wraps
from typing import Callable, Literal

import numpy as np


def to_uint8(x: np.ndarray, normalize: bool = False) -> np.ndarray:
    """Converte ``x`` para uint8.

    Args:
        x: Array numérico de qualquer shape.
        normalize: Se True, reescala min..max para 0..255 (imagem constante vira
            zeros); se False, arredonda e limita (clip) a 0..255.

    Returns:
        Array uint8 com o mesmo shape de ``x``.
    """
    x = np.asarray(x, dtype=np.float64)
    if normalize:
        lo, hi = x.min(), x.max()
        if hi == lo:
            return np.zeros(x.shape, dtype=np.uint8)
        x = (x - lo) * (255.0 / (hi - lo))
    return np.clip(np.rint(x), 0, 255).astype(np.uint8)


def per_channel(f: Callable[..., np.ndarray]) -> Callable[..., np.ndarray]:
    """Decorador: aplica ``f(canal, ...)`` a cada canal de uma imagem RGB.

    Imagens cinza (2D) vão direto a ``f``.

    Args:
        f: Função ``f(canal, *args, **kwargs)`` que devolve ``ndarray`` (não ``Result``).

    Returns:
        Função equivalente que aceita imagem cinza (H, W) ou RGB (H, W, 3) e
        empilha os canais processados.
    """

    @wraps(f)
    def wrapper(img: np.ndarray, *args, **kwargs) -> np.ndarray:
        if img.ndim == 2:
            return f(img, *args, **kwargs)
        return np.stack(
            [f(img[..., c], *args, **kwargs) for c in range(img.shape[-1])], axis=-1
        )

    return wrapper


def image_kind(img: np.ndarray) -> Literal["gray", "rgb"]:
    """Classifica a imagem como cinza ou RGB.

    Args:
        img: Imagem (H, W) ou (H, W, 3).

    Returns:
        ``"gray"`` para (H, W) e ``"rgb"`` para (H, W, 3).

    Raises:
        ValueError: Se o shape não for nenhum dos dois.
    """
    if img.ndim == 2:
        return "gray"
    if img.ndim == 3 and img.shape[2] == 3:
        return "rgb"
    raise ValueError(f"Formato de imagem não suportado: {img.shape}")
