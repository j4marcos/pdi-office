"""Tipos do contrato de operações: ``Param``, ``Result`` e ``Operation``."""

from dataclasses import dataclass, field
from typing import Callable, Literal

import numpy as np


@dataclass
class Param:
    """Parâmetro ajustável de uma operação; a interface gera o controle a partir dele."""

    name: str                       # chave passada à função: "sigma"
    label: str                      # texto na UI: "Desvio padrão σ"
    kind: Literal["int", "float", "bool", "choice"]
    default: float | int | bool | str
    min: float | None = None
    max: float | None = None
    step: float | None = None
    choices: list[str] | None = None   # usado quando kind == "choice"
    odd_only: bool = False             # tamanho de janela (3, 5, 7...)


@dataclass
class Result:
    """Saída de uma operação.

    images: lista de (título, imagem uint8). Cinza (H, W) ou RGB (H, W, 3).
    plots:  lista de (título, dict) para a aba de gráficos. Formatos aceitos:
        {"type": "hist",  "data": np.ndarray (256,), "mark": int | None}
        {"type": "curve", "data": (x: np.ndarray, y: np.ndarray)}
        {"type": "image", "data": np.ndarray uint8}
    info:   métricas em texto, ex.: {"Tempo": "0.12 s", "Limiar": "128"}
    """

    images: list[tuple[str, np.ndarray]]
    plots: list[tuple[str, dict]] = field(default_factory=list)
    info: dict[str, str] = field(default_factory=dict)


@dataclass
class Operation:

    """Descrição de um processo registrável."""

    id: str                         # identificador único: "butterworth_lp"
    name: str                       # nome na UI: "Filtro Butterworth passa-baixa"
    category: str                   # agrupamento na lista: "Frequência"
    supports: set[str]              # {"gray"}, {"rgb"} ou {"gray", "rgb"}
    params: list[Param]
    run: Callable[..., Result]      # run(img: np.ndarray, **params) -> Result
    