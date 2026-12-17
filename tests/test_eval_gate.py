import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "eval_script", Path(__file__).resolve().parent.parent / "scripts" / "eval.py"
)
eval_script = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eval_script)


def test_gate_passes_when_above_minimum():
    assert eval_script.check({"type_macro_f1": 0.8}, {"type_macro_f1": 0.7}) == []


def test_gate_fails_when_below_minimum():
    failures = eval_script.check({"type_macro_f1": 0.6}, {"type_macro_f1": 0.7})
    assert failures == ["type_macro_f1: 0.600 < 0.700"]
