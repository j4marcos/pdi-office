"""Transformações de intensidade pontuais: logarítmica e de potência (gama).

Valem para cinza e RGB: a transformação é aplicada a cada valor de intensidade,
então o resultado em RGB é o mesmo de aplicá-la canal a canal.
"""

import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import to_uint8

CATEGORIA = "Intensidade"
_NIVEIS = np.arange(256, dtype=np.float64)  # eixo x das curvas exibidas em Result.plots
# Ganho que leva r = 255 a s = 255 em s = c·ln(1 + r): o resultado usa toda a faixa.
C_LOG_PADRAO = 255.0 / np.log(256.0)


def _log(r: np.ndarray, c: float) -> np.ndarray:
    return c * np.log1p(r.astype(np.float64))


def _potencia(r: np.ndarray, c: float, gamma: float) -> np.ndarray:
    return 255.0 * c * (r.astype(np.float64) / 255.0) ** gamma


def log_transform(img: np.ndarray, c: float = C_LOG_PADRAO) -> Result:
    """Transformação logarítmica: ``s = c · ln(1 + r)``, limitada a 0-255.

    Expande os tons escuros e comprime os claros. O ganho ``c`` controla o brilho do
    resultado: com o padrão (≈ 46) o valor 255 continua em 255; ``c`` menor escurece.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        c: Ganho da transformação (maior que 0).

    Returns:
        Result com a imagem transformada e a curva ``s(r)`` em ``plots``.

    Raises:
        ValueError: Se ``c`` for menor ou igual a 0.
    """
    if c <= 0:
        raise ValueError(f"O ganho c deve ser > 0 (recebido {c:g})")
    return Result(
        images=[("Logarítmica", to_uint8(_log(img, c)))],
        plots=[("Curva s = c·ln(1 + r)", {"type": "curve", "data": (_NIVEIS, to_uint8(_log(_NIVEIS, c)))})],
    )


def power_transform(img: np.ndarray, c: float = 1.0, gamma: float = 1.0) -> Result:
    """Transformação de potência (gama): ``s = 255 · c · (r / 255)^γ``, limitada a 0-255.

    Com ``γ < 1`` a imagem clareia (expande os tons escuros); com ``γ > 1`` escurece.
    ``c = 1`` e ``γ = 1`` devolvem a imagem original.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        c: Ganho da transformação (maior que 0).
        gamma: Expoente γ (maior que 0).

    Returns:
        Result com a imagem transformada e a curva ``s(r)`` em ``plots``.

    Raises:
        ValueError: Se ``c`` ou ``gamma`` forem menores ou iguais a 0.
    """
    if c <= 0 or gamma <= 0:
        raise ValueError(f"c e γ devem ser > 0 (recebido c={c:g}, γ={gamma:g})")
    return Result(
        images=[("Potência", to_uint8(_potencia(img, c, gamma)))],
        plots=[("Curva s = c·r^γ", {"type": "curve", "data": (_NIVEIS, to_uint8(_potencia(_NIVEIS, c, gamma)))})],
    )


_AMBOS = {"gray", "rgb"}

register(Operation(
    id="log", name="Transformação logarítmica", category=CATEGORIA, supports=_AMBOS,
    params=[Param("c", "Ganho c", "float", round(float(C_LOG_PADRAO), 1), 0.1, 100.0, 0.1)],
    run=log_transform))
register(Operation(
    id="power", name="Transformação de potência", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("c", "Ganho c", "float", 1.0, 0.1, 5.0, 0.1),
        Param("gamma", "Gama γ", "float", 1.0, 0.1, 10.0, 0.1),
    ],
    run=power_transform))
