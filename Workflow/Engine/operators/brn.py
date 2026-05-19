from typing import Any, Callable, Mapping
from ..errors import OperatorContractError, DuplicateBranchNameError

def _validate_branch(b: dict):
    if "fn" not in b or not callable(b["fn"]):
        raise OperatorContractError("[brn] each branch must provide a callable 'fn'.")
    if "name" not in b or not isinstance(b["name"], str) or not b["name"].strip():
        raise OperatorContractError("[brn] each branch must have a non-empty string 'name'.")
    if "args" in b and not isinstance(b["args"], (list, tuple)):
        raise OperatorContractError("[brn] 'args' must be a list/tuple if provided.")
    if "kwargs" in b and not isinstance(b["kwargs"], dict):
        raise OperatorContractError("[brn] 'kwargs' must be a dict if provided.")

def _is_mapping(x: Any) -> bool:
    return isinstance(x, Mapping)

def run(parent_name: str, branches: list[dict]) -> dict[str, Mapping]:
    """
    One-to-many (branch) operator.
    Enforces: one parent → N uniquely named branches; each returns a mapping.
    Returns: {branch_name: output}
    """
    if not isinstance(branches, list) or not branches:
        raise OperatorContractError("[brn] 'branches' must be a non-empty list of branch specs.")

    names = []
    for b in branches:
        _validate_branch(b)
        names.append(b["name"])

    if len(set(names)) != len(names):
        dupes = [n for n in names if names.count(n) > 1]
        raise DuplicateBranchNameError(f"[brn] duplicate branch names: {sorted(set(dupes))}")

    outs: dict[str, Mapping] = {}
    for b in branches:
        name = b["name"]
        fn: Callable = b["fn"]
        args = tuple(b.get("args", ()))
        kwargs = dict(b.get("kwargs", {}))
        print(f"[brn] {parent_name} -> {name}")
        out = fn(*args, **kwargs)
        if not _is_mapping(out):
            raise OperatorContractError(f"[brn:{name}] branch must return a mapping, got {type(out).__name__}.")
        outs[name] = out

    return outs
