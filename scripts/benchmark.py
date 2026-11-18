"""Mede o tempo de cada operação registrada em imagens 1024x1024 (cinza e RGB).

Uso: ``PYTHONPATH=src python scripts/benchmark.py [lado]``. Meta do projeto: até ~2 s por operação.
"""

import importlib
import pkgutil
import sys
import time

import numpy as np

import pdi.ops
from pdi.core import registry

META_S = 2.0


def main(lado: int = 1024) -> int:
    """Roda todas as operações e imprime uma tabela; devolve 1 se alguma passar da meta."""
    for m in pkgutil.iter_modules(pdi.ops.__path__):
        importlib.import_module(f"pdi.ops.{m.name}")
    rng = np.random.default_rng(0)
    imagens = {
        "gray": rng.integers(0, 256, (lado, lado), dtype=np.uint8),
        "rgb": rng.integers(0, 256, (lado, lado, 3), dtype=np.uint8),
    }
    lentas = 0
    print(f"{'operação':<28}{'cinza (s)':>10}{'rgb (s)':>10}")
    for op in registry.all_ops():
        tempos = []
        for tipo in ("gray", "rgb"):
            if tipo not in op.supports:
                tempos.append(None)
                continue
            t = time.perf_counter()
            op.run(imagens[tipo])
            tempos.append(time.perf_counter() - t)
        lentas += any(t is not None and t > META_S for t in tempos)
        cel = [f"{t:>10.2f}" if t is not None else f"{'-':>10}" for t in tempos]
        marca = "  > meta" if any(t is not None and t > META_S for t in tempos) else ""
        print(f"{op.name:<28}{cel[0]}{cel[1]}{marca}")
    return 1 if lentas else 0


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 1024))
