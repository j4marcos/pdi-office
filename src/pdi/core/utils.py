"""Utilitários compartilhados pelas operações (conversão, canais, tipo de imagem)."""

from functools import wraps
from typing import Callable, Literal

import numpy as np


def to_uint8(x: np.ndarray, normalize: bool = False) -> np.ndarray:
    """Converte ``x`` para uint8.

    ``normalize=True`` reescala min..max para 0..255 (imagem constante vira zeros);
    ``normalize=False`` arredonda e limita (clip) a 0..255.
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

    Imagens cinza (2D) vão direto a ``f``. ``f`` deve devolver ``ndarray``.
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
    """Devolve ``"gray"`` para (H, W) e ``"rgb"`` para (H, W, 3)."""
    if img.ndim == 2:
        return "gray"
    if img.ndim == 3 and img.shape[2] == 3:
        return "rgb"
    raise ValueError(f"Formato de imagem não suportado: {img.shape}")
