"""Decomposição em componentes de cor: RGB e HSV (só para imagens RGB)."""

import cv2
import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Result

CATEGORIA = "Cor"


def rgb_decomposition(img: np.ndarray) -> Result:
    """Separa os canais R, G e B em três imagens em escala de cinza.

    Args:
        img: Imagem RGB uint8 (H, W, 3).

    Returns:
        Result com "R", "G" e "B", cada uma (H, W) uint8.
    """
    return Result(images=[(nome, np.ascontiguousarray(img[..., i])) for i, nome in enumerate("RGB")])


def hsv_decomposition(img: np.ndarray) -> Result:
    """Separa os canais H, S e V em três imagens em escala de cinza.

    O H do OpenCV em 8 bits vai de 0 a 179 e é reescalado para 0-255 para exibição;
    S e V já estão em 0-255.

    Args:
        img: Imagem RGB uint8 (H, W, 3).

    Returns:
        Result com "H", "S" e "V", cada uma (H, W) uint8.
    """
    h, s, v = cv2.split(cv2.cvtColor(img, cv2.COLOR_RGB2HSV))
    h = np.rint(h.astype(np.float64) * 255.0 / 179.0).astype(np.uint8)
    return Result(images=[("H", h), ("S", s), ("V", v)])


register(Operation(
    id="rgb_decomp", name="Decomposição RGB", category=CATEGORIA,
    supports={"rgb"}, params=[], run=rgb_decomposition))
register(Operation(
    id="hsv_decomp", name="Decomposição HSV", category=CATEGORIA,
    supports={"rgb"}, params=[], run=hsv_decomposition))
