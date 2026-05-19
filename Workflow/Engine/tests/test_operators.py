# Run with:  python Workflow/Engine/tests/test_operators.py
# (No pytest required.)

import os, sys
sys.path.append(os.path.abspath("."))

from Workflow.Engine.operators.seq import run as seq
from Workflow.Engine.operators.brn import run as brn
from Workflow.Engine.operators.agg import run as agg
from Workflow.Engine.errors import OperatorContractError, DuplicateBranchNameError

# ---- Helpers (fake stages) ----
def stage_ok(*args, **kwargs):
    return {"ok": True, "args": args, "kwargs": kwargs}

def stage_nonmapping(*args, **kwargs):
    return "not-a-mapping"

def sink_ok(**kwargs):
    # expects mapping-like upstream inputs, returns mapping
    return {"merged": list(kwargs.keys())}

def sink_requires_specific_args(ingest_output, topics_output, **kwargs):
    return {"ok": True}

# ---- Tests ----
def test_seq_ok():
    out = seq("seq_ok", stage_ok, {"x": 1})
    assert isinstance(out, dict) and out["ok"] is True

def test_seq_non_mapping_raises():
    try:
        seq("seq_nonmap", stage_nonmapping, {})
    except OperatorContractError:
        pass
    else:
        raise AssertionError("seq should have raised OperatorContractError on non-mapping output")

def test_brn_ok():
    outs = brn("parent", [
        {"name": "b1", "fn": stage_ok, "args": ({"a": 1},), "kwargs": {}},
        {"name": "b2", "fn": stage_ok, "args": ({"b": 2},), "kwargs": {}},
    ])
    assert set(outs.keys()) == {"b1", "b2"}
    assert all(isinstance(v, dict) for v in outs.values())

def test_brn_duplicate_names_raises():
    try:
        brn("parent", [
            {"name": "dup", "fn": stage_ok, "args": (), "kwargs": {}},
            {"name": "dup", "fn": stage_ok, "args": (), "kwargs": {}},
        ])
    except DuplicateBranchNameError:
        pass
    else:
        raise AssertionError("brn should have raised DuplicateBranchNameError for duplicate names")

def test_brn_non_mapping_branch_raises():
    try:
        brn("parent", [
            {"name": "good", "fn": stage_ok, "args": (), "kwargs": {}},
            {"name": "bad", "fn": stage_nonmapping, "args": (), "kwargs": {}},
        ])
    except OperatorContractError:
        pass
    else:
        raise AssertionError("brn should have raised OperatorContractError for non-mapping branch output")

def test_agg_ok():
    inputs = {"a": {"x": 1}, "b": {"y": 2}}
    out = agg("agg_ok", sink_ok, inputs=inputs)
    assert isinstance(out, dict) and "merged" in out

def test_agg_signature_mismatch_raises():
    try:
        # sink_requires_specific_args expects named args 'ingest_output' and 'topics_output'
        inputs = {"wrong_name": {"x": 1}}
        agg("agg_sig", sink_requires_specific_args, inputs=inputs)
    except OperatorContractError:
        pass
    else:
        raise AssertionError("agg should have raised OperatorContractError for signature mismatch")

if __name__ == "__main__":
    # simple runner
    tests = [v for k, v in globals().items() if k.startswith("test_") and callable(v)]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"[PASS] {t.__name__}")
        except Exception as e:
            failed += 1
            print(f"[FAIL] {t.__name__}: {e}")
    if failed:
        raise SystemExit(1)
    print("All operator tests passed.")
