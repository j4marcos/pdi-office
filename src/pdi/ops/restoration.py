"""Restauração: filtro adaptativo de mediana (Gonzalez & Woods)."""

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

from pdi.core.registry import register
from pdi.core.types import Operation, Param, Result
from pdi.core.utils import per_channel
from pdi.ops.noise import pixels_alterados

FAIXA = 64  # linhas processadas por vez; limita a memória das janelas


@per_channel
def _adaptive(img: np.ndarray, smax: int) -> np.ndarray:
    pad = smax // 2
    padded = np.pad(img, pad, mode="symmetric")  # equivale a BORDER_REFLECT
    out = np.empty_like(img)
    for r0 in range(0, img.shape[0], FAIXA):
        r1 = min(img.shape[0], r0 + FAIXA)
        rows = padded[r0:r1 + 2 * pad]
        z = img[r0:r1]
        res = np.empty_like(z).ravel()
        pend = np.arange(z.size)
        for s in range(3, smax + 1, 2):
            off = pad - s // 2
            janelas = sliding_window_view(
                rows[off:rows.shape[0] - off, off:rows.shape[1] - off], (s, s)
            ).reshape(z.size, s * s)[pend]
            k = s * s // 2
            zmed = np.partition(janelas, k, axis=1)[:, k]
            zmin, zmax = janelas.min(axis=1), janelas.max(axis=1)
            zc = z.ravel()[pend]
            # Estágio A: mediana não é impulso (zmin < zmed < zmax)?
            a_ok = (zmed > zmin) & (zmed < zmax)
            # Estágio B: o pixel central não é impulso -> fica; senão vira a mediana.
            res[pend[a_ok]] = np.where((zc > zmin) & (zc < zmax), zc, zmed)[a_ok]
            if s == smax:  # sem resolução na janela máxima: devolve a mediana
                res[pend[~a_ok]] = zmed[~a_ok]
            pend = pend[~a_ok]
            if pend.size == 0:
                break
        out[r0:r1] = res.reshape(z.shape)
    return out


def adaptive_median(img: np.ndarray, smax: int = 7) -> Result:
    """Filtro adaptativo de mediana (estágios A e B de Gonzalez & Woods).

    A janela cresce de 3 até ``smax`` enquanto a mediana for um impulso
    (igual ao mínimo ou ao máximo local); o pixel só é trocado se ele próprio
    for um impulso.

    Args:
        img: Imagem uint8, (H, W) ou (H, W, 3).
        smax: Tamanho máximo (ímpar) da janela.

    Returns:
        Result com a imagem restaurada e a % de pixels alterados em ``info``.

    Raises:
        ValueError: Se ``smax`` for menor que 3 ou par.
    """
    if smax < 3 or smax % 2 == 0:
        raise ValueError(f"smax deve ser ímpar e >= 3 (recebido {smax})")
    out = _adaptive(img, smax)
    return Result(images=[("Resultado", out)], info=pixels_alterados(img, out))


register(Operation(
    id="adaptive_median", name="Mediana adaptativa", category="Restauração",
    supports={"gray", "rgb"},
    params=[Param("smax", "Janela máxima S_max", "int", 7, 3, 31, 2, odd_only=True)],
    run=adaptive_median))
