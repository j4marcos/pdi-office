"""Registro global das operações disponíveis para a interface."""

from pdi.core.types import Operation

_OPS: dict[str, Operation] = {}

def register(op: Operation) -> None:
    """Registra uma operação.

    Args:
        op: Operação a registrar.

    Raises:
        ValueError: Se já existe uma operação com o mesmo ``id``.
    """
    if op.id in _OPS:
        raise ValueError(f"Operação duplicada: {op.id}")
    _OPS[op.id] = op

def get(op_id: str) -> Operation:
    """Devolve a operação registrada com o ``id`` dado.

    Args:
        op_id: Identificador da operação.

    Returns:
        A operação registrada.

    Raises:
        KeyError: Se não há operação com esse ``id``.
    """
    return _OPS[op_id]

def all_ops() -> list[Operation]:
    """Devolve todas as operações registradas, na ordem de registro."""
    return list(_OPS.values())

def available_for(kind: str) -> list[Operation]:
    """Devolve as operações que aceitam o tipo de imagem dado.

    Args:
        kind: Tipo da imagem: ``"gray"`` ou ``"rgb"``.

    Returns:
        Operações cujo ``supports`` contém ``kind``, na ordem de registro.
    """
    return [op for op in _OPS.values() if kind in op.supports]