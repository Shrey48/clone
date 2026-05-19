import inspect
from typing import Mapping, Callable, Any
from ..errors import OperatorContractError

def _is_mapping(x: Any) -> bool:
    return isinstance(x, Mapping)

def _bind_signature(fn: Callable, kwargs: dict):
    try:
        sig = inspect.signature(fn)
        sig.bind_partial(**kwargs)  # partial okay; stage may have defaults
    except TypeError as e:
        raise OperatorContractError(f"[agg] argument mismatch for sink '{getattr(fn, '__name__', 'fn')}': {e}")

def run(name: str, fn: Callable, inputs: dict, **kwargs):
    """
    Many-to-one (aggregation) operator.
    Enforces: 'inputs' dict (named kwargs for sink), sink returns a mapping.
    """
    if not callable(fn):
        raise OperatorContractError(f"[agg:{name}] 'fn' must be callable.")
    if not isinstance(inputs, dict) or not inputs:
        raise OperatorContractError(f"[agg:{name}] 'inputs' must be a non-empty dict of upstream outputs.")

    # Ensure inputs are mappings (stage outputs)
    for k, v in inputs.items():
        if not _is_mapping(v):
            raise OperatorContractError(f"[agg:{name}] input '{k}' must be a mapping, got {type(v).__name__}.")

    call_kwargs = {**inputs, **kwargs}
    _bind_signature(fn, call_kwargs)

    print(f"[agg] {name}")
    out = fn(**call_kwargs)
    if not _is_mapping(out):
        raise OperatorContractError(f"[agg:{name}] sink must return a mapping, got {type(out).__name__}.")
    return out
