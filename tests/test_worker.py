"""Testes de `run_operation` e `OperationWorker` (`gui/worker.py`)."""

import numpy as np
import pytest
from PySide6.QtCore import QCoreApplication, Qt

import pdi.ops.noise  # noqa: F401  (registra os ruídos)
import pdi.ops.spatial  # noqa: F401
from pdi.core import registry
from pdi.core.types import Operation, Result
from pdi.gui.worker import OperationWorker, run_operation


@pytest.fixture(scope="module")
def app():
    return QCoreApplication.instance() or QCoreApplication([])


def _img():
    return np.random.default_rng(0).integers(0, 256, (16, 16), dtype=np.uint8)


def _roda(op, img, params):
    """Roda o worker e devolve (resultados, erros) coletados com conexão direta."""
    ok, erros = [], []
    w = OperationWorker(op, img, params)
    w.succeeded.connect(ok.append, Qt.DirectConnection)
    w.failed.connect(erros.append, Qt.DirectConnection)
    w.start()
    assert w.wait(10_000)
    return ok, erros


def test_run_operation_acrescenta_o_tempo():
    res = run_operation(registry.get("median"), _img(), {"ksize": 3})
    assert res.info["Tempo de execução"].endswith(" s")


def test_run_operation_deixa_o_erro_passar():
    with pytest.raises(ValueError):
        run_operation(registry.get("noise_salt_pepper"), _img(), {"ps": 1.0, "pp": 1.0})


def test_worker_sucesso(app):
    ok, erros = _roda(registry.get("median"), _img(), {"ksize": 3})
    assert erros == [] and len(ok) == 1 and "Tempo de execução" in ok[0].info


def test_worker_mostra_a_mensagem_do_sal_e_pimenta_e_continua_utilizavel(app):
    # critério de aceite da #3: Ps = Pp = 1,0
    ok, erros = _roda(registry.get("noise_salt_pepper"), _img(), {"ps": 1.0, "pp": 1.0})
    assert ok == [] and erros == ["Ps + Pp deve ser <= 1 (recebido 2)"]
    ok, erros = _roda(registry.get("noise_salt_pepper"), _img(), {"ps": 0.1, "pp": 0.1})  # depois do erro, funciona
    assert erros == [] and len(ok) == 1


def test_worker_erro_inesperado_nao_derruba(app):
    def quebra(img):
        raise RuntimeError("boom")

    op = Operation(id="x", name="Quebrada", category="t", supports={"gray"}, params=[], run=quebra)
    ok, erros = _roda(op, _img(), {})
    assert ok == [] and erros == ["Erro inesperado em Quebrada: RuntimeError: boom"]


def test_worker_nao_altera_a_imagem(app):
    img = _img()
    copia = img.copy()
    _roda(registry.get("median"), img, {"ksize": 5})
    assert np.array_equal(img, copia)
