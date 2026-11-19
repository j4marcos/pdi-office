"""Transformações de intensidade pontuais: logarítmica e de potência (gama).

Valem para cinza e RGB: a transformação é aplicada a cada valor de intensidade,
então o resultado em RGB é o mesmo de aplicá-la canal a canal.
"""

import numpy as np

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import to_uint8

CATEGORIA = "Intensidade"
_ALTURA_HIST = 200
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


def _histograma_img(img: np.ndarray, marcar: int | None = None) -> np.ndarray:
    """Desenha o histograma de ``img`` como imagem uint8 (200 x 256).

    Fundo branco, barras cinza e, se ``marcar`` for dado, uma linha preta
    vertical na coluna correspondente a esse nível de cinza.
    """
    h = np.bincount(img.ravel(), minlength=256)
    barras = np.round(h / h.max() * (_ALTURA_HIST - 1)).astype(int)
    linhas = np.arange(_ALTURA_HIST)[:, None]
    canvas = to_uint8(np.full((_ALTURA_HIST, 256), 255))
    canvas[linhas >= (_ALTURA_HIST - barras)[None, :]] = 100
    if marcar is not None:
        canvas[:, int(marcar)] = 0
    return canvas


def threshold(img: np.ndarray, k: int = 128) -> Result:
    """Limiarização simples: 255 onde ``img >= k`` e 0 no restante.

    Args:
        img: Imagem uint8 em tons de cinza, (H, W).
        k: Limiar, de 0 a 255.

    Returns:
        Result com a imagem binária e o histograma com ``k`` marcado.

    Raises:
        ValueError: Se k estiver fora de 0-255.
    """
    if not 0 <= k <= 255:
        raise ValueError(f"k deve estar entre 0 e 255 (recebido {k:g})")
    k = int(k)
    binaria = to_uint8(np.where(img >= k, 255, 0))
    return Result(images=[
        ("Binária", binaria),
        ("Histograma (k marcado)", _histograma_img(img, marcar=int(k))),
    ])


def histogram_equalization(img: np.ndarray) -> Result:
    """Equalização de histograma pela CDF: s = round(255 · (CDF(r) - CDFmin) / (N - CDFmin)).

    Args:
        img: Imagem uint8 em tons de cinza, (H, W).

    Returns:
        Result com a imagem equalizada e os histogramas antes e depois.
        Uma imagem de intensidade constante é devolvida sem alteração.
    """
    h = np.bincount(img.ravel(), minlength=256)
    cdf = np.cumsum(h)
    cdf_min = cdf[h > 0].min()
    total = img.size
    if total == cdf_min:  # um único nível de cinza: nada a equalizar
        eq = img.copy()
    else:
        lut = np.round((cdf - cdf_min) / (total - cdf_min) * 255)
        eq = to_uint8(lut)[img]
    return Result(images=[
        ("Equalizada", eq),
        ("Histograma antes", _histograma_img(img)),
        ("Histograma depois", _histograma_img(eq)),
    ])


def intensity_slicing(img: np.ndarray, a: int = 100, b: int = 180, preservar_fundo: bool = True) -> Result:
    """Fatiamento por intensidade: realça (255) os pixels com ``a <= r <= b``.

    Args:
        img: Imagem uint8 em tons de cinza, (H, W).
        a: Limite inferior da faixa (inclusive).
        b: Limite superior da faixa (inclusive).
        preservar_fundo: Se verdadeiro (1), os pixels fora da faixa mantêm o valor
            original; se falso (0), viram 0.

    Returns:
        Result com a imagem fatiada.

    Raises:
        ValueError: Se a ou b estiverem fora de 0-255, ou se a > b.
    """
    if not (0 <= a <= 255 and 0 <= b <= 255):
        raise ValueError(f"A e B devem estar entre 0 e 255 (recebido A={a:g}, B={b:g})")
    if a > b:
        raise ValueError(f"A deve ser <= B (recebido A={a:g}, B={b:g})")
    a, b = int(a), int(b)
    out = img.copy() if preservar_fundo else np.zeros_like(img)
    out[(img >= a) & (img <= b)] = 255
    return Result(images=[("Resultado", out)])


_CINZA = {"gray"}

register(Operation(
    id="intensity_threshold", name="Limiarização", category=CATEGORIA, supports=_CINZA,
    params=[Param("k", "Limiar k", "float", 128.0, 0.0, 255.0, 1.0)],
    run=threshold))
register(Operation(
    id="intensity_hist_eq", name="Equalização de histograma", category=CATEGORIA, supports=_CINZA,
    params=[],
    run=histogram_equalization))
register(Operation(
    id="intensity_slicing", name="Fatiamento por intensidade", category=CATEGORIA, supports=_CINZA,
    params=[
        Param("a", "Limite inferior A", "float", 100.0, 0.0, 255.0, 1.0),
        Param("b", "Limite superior B", "float", 180.0, 0.0, 255.0, 1.0),
        Param("preservar_fundo", "Fundo: 1 = preservar, 0 = zero", "float", 1.0, 0.0, 1.0, 1.0),
    ],
    run=intensity_slicing))
