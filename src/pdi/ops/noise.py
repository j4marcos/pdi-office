"""Ruídos: gaussiano aditivo, sal, pimenta e sal e pimenta.

Cada função aceita ``seed`` (fora da UI) para resultados reprodutíveis nos testes.
Em RGB o ruído é sorteado de forma independente em cada canal.
"""

import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel, to_uint8

CATEGORIA = "Ruído"


@per_channel
def _gauss(img: np.ndarray, mean: float, std: float, rng: np.random.Generator) -> np.ndarray:
    return to_uint8(img + rng.normal(mean, std, img.shape))


@per_channel
def _impulso(img: np.ndarray, ps: float, pp: float, rng: np.random.Generator) -> np.ndarray:
    u = rng.random(img.shape)
    out = img.copy()
    out[u < ps] = 255
    out[(u >= ps) & (u < ps + pp)] = 0
    return out


def gaussian_noise(img: np.ndarray, mean: float = 0.0, std: float = 20.0, seed: int | None = None) -> Result:
    return Result(images=[("Resultado", _gauss(img, mean, std, np.random.default_rng(seed)))])


def salt_noise(img: np.ndarray, p: float = 0.05, seed: int | None = None) -> Result:
    return Result(images=[("Resultado", _impulso(img, p, 0.0, np.random.default_rng(seed)))])


def pepper_noise(img: np.ndarray, p: float = 0.05, seed: int | None = None) -> Result:
    return Result(images=[("Resultado", _impulso(img, 0.0, p, np.random.default_rng(seed)))])


def salt_pepper_noise(img: np.ndarray, ps: float = 0.05, pp: float = 0.05, seed: int | None = None) -> Result:
    if ps + pp > 1:
        raise ValueError(f"Ps + Pp deve ser <= 1 (recebido {ps + pp:.2f})")
    return Result(images=[("Resultado", _impulso(img, ps, pp, np.random.default_rng(seed)))])


_AMBOS = {"gray", "rgb"}

register(Operation(
    id="noise_gauss", name="Ruído gaussiano", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("mean", "Média", "float", 0.0, -100.0, 100.0, 1.0),
        Param("std", "Desvio padrão", "float", 20.0, 0.0, 100.0, 1.0),
    ],
    run=gaussian_noise))
register(Operation(
    id="noise_salt", name="Ruído sal", category=CATEGORIA, supports=_AMBOS,
    params=[Param("p", "Probabilidade", "float", 0.05, 0.0, 1.0, 0.01)],
    run=salt_noise))
register(Operation(
    id="noise_pepper", name="Ruído pimenta", category=CATEGORIA, supports=_AMBOS,
    params=[Param("p", "Probabilidade", "float", 0.05, 0.0, 1.0, 0.01)],
    run=pepper_noise))
register(Operation(
    id="noise_salt_pepper", name="Ruído sal e pimenta", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("ps", "Probabilidade sal Ps", "float", 0.05, 0.0, 1.0, 0.01),
        Param("pp", "Probabilidade pimenta Pp", "float", 0.05, 0.0, 1.0, 0.01),
    ],
    run=salt_pepper_noise))
