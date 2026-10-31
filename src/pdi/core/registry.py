from pdi.core.types import Operation

_OPS: dict[str, Operation] = {}

def register(op: Operation) -> None:
    if op.id in _OPS:
        raise ValueError(f"Operação duplicada: {op.id}")
    _OPS[op.id] = op

def get(op_id: str) -> Operation:
    return _OPS[op_id]

def all_ops() -> list[Operation]:
    return list(_OPS.values())

def available_for(kind: str) -> list[Operation]:
    """kind = 'gray' ou 'rgb'"""
    return [op for op in _OPS.values() if kind in op.supports]