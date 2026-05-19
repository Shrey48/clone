from typing import Any, Mapping, Callable
from ..errors import OperatorContractError

def _is_mapping(x: Any) -> bool:
    return isinstance(x, Mapping)

def run(name: str, fn: Callable, *args, **kwargs):
    """
    One-to-one (sequential) operator.
    Enforces: single callable stage, returns a mapping (dict-like).
    """
    if not callable(fn):
        raise OperatorContractError(f"[seq:{name}] 'fn' must be callable.")

    if len(args) > 10:
        # sanity guard for demo: seq shouldn't fan-in via positional args
        raise OperatorContractError(f"[seq:{name}] too many positional inputs; expected a single upstream context.")

    print(f"[seq] {name}")
    out = fn(*args, **kwargs)

    if not _is_mapping(out):
        raise OperatorContractError(f"[seq:{name}] stage must return a mapping (dict-like), got {type(out).__name__}.")

    return out
