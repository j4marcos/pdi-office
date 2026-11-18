"""Execução de uma operação em segundo plano, com tempo medido e erros capturados."""

import time

import numpy as np
from PySide6.QtCore import QThread, Signal

from pdi.core.types import Operation, Result


def run_operation(op: Operation, img: np.ndarray, params: dict) -> Result:
    """Executa ``op`` e acrescenta o tempo de execução em ``Result.info``.

    Args:
        op: Operação a executar.
        img: Imagem de entrada (nunca é alterada pelas operações).
        params: Parâmetros nomeados, como gerados pelo painel a partir dos ``Param``.

    Returns:
        O ``Result`` da operação, com a chave "Tempo de execução" (ex.: ``"0.12 s"``) em ``info``.

    Raises:
        Exception: Qualquer erro levantado por ``op.run`` (por exemplo ``ValueError`` do
            ruído sal e pimenta com Ps + Pp > 1) segue para quem chamou.
    """
    inicio = time.perf_counter()
    resultado = op.run(img, **params)
    resultado.info["Tempo de execução"] = f"{time.perf_counter() - inicio:.2f} s"
    return resultado


class OperationWorker(QThread):
    """Thread que roda uma operação sem travar a janela.

    Signals:
        succeeded(Result): A operação terminou; o resultado já traz o tempo em ``info``.
        failed(str): A operação levantou erro; a mensagem está pronta para exibir ao usuário.
            A thread termina normalmente nos dois casos, então o app continua utilizável.
    """

    succeeded = Signal(object)
    failed = Signal(str)

    def __init__(self, op: Operation, img: np.ndarray, params: dict, parent=None) -> None:
        """Prepara a execução (nada roda até chamar ``start()``).

        Args:
            op: Operação a executar.
            img: Imagem de entrada.
            params: Parâmetros nomeados da operação.
            parent: ``QObject`` pai, opcional.
        """
        super().__init__(parent)
        self._op, self._img, self._params = op, img, params

    def run(self) -> None:
        """Corpo da thread: executa a operação e emite ``succeeded`` ou ``failed``."""
        try:
            resultado = run_operation(self._op, self._img, self._params)
        except ValueError as erro:  # entrada inválida: a mensagem da operação já é clara
            self.failed.emit(str(erro))
        except Exception as erro:  # noqa: BLE001  (qualquer falha não pode derrubar o app)
            self.failed.emit(f"Erro inesperado em {self._op.name}: {type(erro).__name__}: {erro}")
        else:
            self.succeeded.emit(resultado)
