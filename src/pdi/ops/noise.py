"""Ruídos: gaussiano aditivo, sal, pimenta e sal e pimenta.

Cada função aceita ``seed`` (fora da UI) para resultados reprodutíveis nos testes.
Em RGB o ruído é sorteado de forma independente em cada canal.
"""

import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel, to_uint8

CATEGORIA = "Ruído"


def pixels_alterados(original: np.ndarray, saida: np.ndarray) -> dict[str, str]:
    """Métrica para ``Result.info``: porcentagem de pixels que mudaram.

    Em RGB, o pixel conta como alterado se qualquer canal mudou.

    Args:
        original: Imagem de entrada.
        saida: Imagem processada, do mesmo shape.

    Returns:
        Dicionário com a chave "Pixels alterados" (ex.: ``"4.95%"``).
    """
    mudou = original != saida
    if mudou.ndim == 3:
        mudou = mudou.any(axis=2)
    return {"Pixels alterados": f"{mudou.mean():.2%}"}


def _resultado(img: np.ndarray, out: np.ndarray) -> Result:
    return Result(images=[("Resultado", out)], info=pixels_alterados(img, out))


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
    """Soma ruído gaussiano.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        mean: Média do ruído.
        std: Desvio padrão do ruído.
        seed: Semente do gerador, opcional.

    Returns:
        Result com a imagem ruidosa (valores limitados a 0-255) e a % de pixels alterados em ``info``.
    """
    return _resultado(img, _gauss(img, mean, std, np.random.default_rng(seed)))


def salt_noise(img: np.ndarray, p: float = 0.05, seed: int | None = None) -> Result:
    """Ruído sal: pixels em 255 com probabilidade ``p``.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        p: Probabilidade de cada pixel virar 255.
        seed: Semente do gerador, opcional.

    Returns:
        Result com a imagem ruidosa e a % de pixels alterados em ``info``.
    """
    return _resultado(img, _impulso(img, p, 0.0, np.random.default_rng(seed)))


def pepper_noise(img: np.ndarray, p: float = 0.05, seed: int | None = None) -> Result:
    """Ruído pimenta: pixels em 0 com probabilidade ``p``.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        p: Probabilidade de cada pixel virar 0.
        seed: Semente do gerador, opcional.

    Returns:
        Result com a imagem ruidosa e a % de pixels alterados em ``info``.
    """
    return _resultado(img, _impulso(img, 0.0, p, np.random.default_rng(seed)))


def salt_pepper_noise(img: np.ndarray, ps: float = 0.05, pp: float = 0.05, seed: int | None = None) -> Result:
    """Ruído sal e pimenta.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        ps: Probabilidade de sal (pixel 255).
        pp: Probabilidade de pimenta (pixel 0).
        seed: Semente do gerador, opcional.

    Returns:
        Result com a imagem ruidosa e a % de pixels alterados em ``info``.

    Raises:
        ValueError: Se ps + pp > 1.
    """
    if ps + pp > 1:
        raise ValueError(f"Ps + Pp deve ser <= 1 (recebido {ps + pp:g})")
    return _resultado(img, _impulso(img, ps, pp, np.random.default_rng(seed)))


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
