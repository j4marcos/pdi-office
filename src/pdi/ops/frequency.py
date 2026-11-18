"""Filtros no domínio da frequência: Gauss e Butterworth, passa-baixa (PB) e passa-alta (PA).

Os filtros H(u, v) são gerados centralizados (frequência zero no centro do espectro).
A imagem é espelhada para 2M x 2N antes da FFT (sem isso o filtro "dá a volta" nas
bordas) e recortada depois. Em RGB a filtragem é feita de forma independente em cada
canal. A D0 é medida em pixels do espectro com padding (2M x 2N).
"""

import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel, to_uint8

CATEGORIA = "Frequência"


def _distancia(shape: tuple[int, int]) -> np.ndarray:
    """Matriz D(u, v) com a distância de cada ponto ao centro do espectro."""
    M, N = shape
    u = np.arange(M) - M // 2
    v = np.arange(N) - N // 2
    V, U = np.meshgrid(v, u)
    return np.sqrt(U ** 2 + V ** 2)


def _mascara(shape: tuple[int, int], familia: str, passa: str, d0: float, n: int) -> np.ndarray:
    """Gera H(u, v) para ``familia`` ('gauss' ou 'butter') e ``passa`` ('baixa' ou 'alta')."""
    D = _distancia(shape)
    if familia == "gauss":
        H = np.exp(-(D ** 2) / (2.0 * d0 ** 2))
    else:
        H = 1.0 / (1.0 + (D / d0) ** (2 * n))
    return 1.0 - H if passa == "alta" else H


def _padded(img: np.ndarray) -> np.ndarray:
    """Espelha a imagem (2M x 2N) para a filtragem não "dar a volta" pelas bordas."""
    M, N = img.shape
    return np.pad(img.astype(np.float64), ((0, M), (0, N)), mode="reflect")


@per_channel
def _filtrar(img: np.ndarray, H: np.ndarray) -> np.ndarray:
    """Filtra um canal com a máscara ``H`` (do tamanho da imagem com padding); devolve float (M, N)."""
    M, N = img.shape
    F = np.fft.fftshift(np.fft.fft2(_padded(img)))
    return np.real(np.fft.ifft2(np.fft.ifftshift(F * H)))[:M, :N]


def _espectro(img: np.ndarray) -> np.ndarray:
    """Espectro de magnitude (log) centralizado; em RGB usa a média dos canais."""
    canal = img if img.ndim == 2 else img.mean(axis=2)
    return np.abs(np.fft.fftshift(np.fft.fft2(_padded(canal))))


def _executar(img: np.ndarray, familia: str, passa: str, d0: float, n: int = 2) -> Result:
    """Aplica o filtro e monta o Result (resultado em ``images``; espectros e máscara em ``plots``).

    O passa-alta tem média ~0 e valores negativos, então é normalizado para 0-255
    (depois de juntar os canais, para não alterar as cores); o passa-baixa só é limitado.
    """
    if d0 <= 0:
        raise ValueError(f"D0 deve ser > 0 (recebido {d0:g})")
    if familia == "butter" and n < 1:
        raise ValueError(f"A ordem n deve ser >= 1 (recebido {n})")
    M, N = img.shape[:2]
    H = _mascara((2 * M, 2 * N), familia, passa, d0, n)
    saida = to_uint8(_filtrar(img, H), normalize=(passa == "alta"))
    F = _espectro(img)
    return Result(
        images=[("Resultado", saida)],
        plots=[
            ("Espectro |F|", {"type": "image", "data": to_uint8(np.log1p(F), normalize=True)}),
            ("Filtro H(u, v)", {"type": "image", "data": to_uint8(H * 255)}),
            ("Espectro filtrado |F·H|", {"type": "image", "data": to_uint8(np.log1p(F * H), normalize=True)}),
        ],
    )


def gaussian_lowpass(img: np.ndarray, d0: float = 30.0) -> Result:
    """Passa-baixa Gaussiano: H = exp(-D² / 2·D0²).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        d0: Frequência de corte.

    Returns:
        Result com a imagem suavizada; espectros e máscara em ``plots``.

    Raises:
        ValueError: Se d0 <= 0.
    """
    return _executar(img, "gauss", "baixa", d0)


def gaussian_highpass(img: np.ndarray, d0: float = 30.0) -> Result:
    """Passa-alta Gaussiano: H = 1 - exp(-D² / 2·D0²).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        d0: Frequência de corte.

    Returns:
        Result com a imagem com bordas realçadas (normalizada); espectros e máscara em ``plots``.

    Raises:
        ValueError: Se d0 <= 0.
    """
    return _executar(img, "gauss", "alta", d0)


def butterworth_lowpass(img: np.ndarray, d0: float = 30.0, n: int = 2) -> Result:
    """Passa-baixa Butterworth de ordem n: H = 1 / (1 + (D/D0)^(2n)).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        d0: Frequência de corte.
        n: Ordem do filtro (quanto maior, mais abrupta a transição).

    Returns:
        Result com a imagem suavizada; espectros e máscara em ``plots``.

    Raises:
        ValueError: Se d0 <= 0 ou n < 1.
    """
    return _executar(img, "butter", "baixa", d0, n)


def butterworth_highpass(img: np.ndarray, d0: float = 30.0, n: int = 2) -> Result:
    """Passa-alta Butterworth de ordem n: H = 1 - 1 / (1 + (D/D0)^(2n)).

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        d0: Frequência de corte.
        n: Ordem do filtro (quanto maior, mais abrupta a transição).

    Returns:
        Result com a imagem com bordas realçadas (normalizada); espectros e máscara em ``plots``.

    Raises:
        ValueError: Se d0 <= 0 ou n < 1.
    """
    return _executar(img, "butter", "alta", d0, n)


_AMBOS = {"gray", "rgb"}

register(Operation(
    id="freq_gauss_pb", name="Gauss passa-baixa", category=CATEGORIA, supports=_AMBOS,
    params=[Param("d0", "Frequência de corte D0", "float", 30.0, 1.0, 500.0, 1.0)],
    run=gaussian_lowpass))
register(Operation(
    id="freq_gauss_pa", name="Gauss passa-alta", category=CATEGORIA, supports=_AMBOS,
    params=[Param("d0", "Frequência de corte D0", "float", 30.0, 1.0, 500.0, 1.0)],
    run=gaussian_highpass))
register(Operation(
    id="freq_butter_pb", name="Butterworth passa-baixa", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("d0", "Frequência de corte D0", "float", 30.0, 1.0, 500.0, 1.0),
        Param("n", "Ordem n", "int", 2, 1, 20, 1),
    ],
    run=butterworth_lowpass))
register(Operation(
    id="freq_butter_pa", name="Butterworth passa-alta", category=CATEGORIA, supports=_AMBOS,
    params=[
        Param("d0", "Frequência de corte D0", "float", 30.0, 1.0, 500.0, 1.0),
        Param("n", "Ordem n", "int", 2, 1, 20, 1),
    ],
    run=butterworth_highpass))