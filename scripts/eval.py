"""Score the model on the held-out split and fail if it drops below eval/thresholds.toml.

Writes reports/eval.json and reports/eval.md (the CI job summary).
"""

from __future__ import annotations

import json
import sys
import tomllib
from pathlib import Path

from sklearn.metrics import accuracy_score, f1_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.baseline import Baseline, is_test, issue_text, load_dataset  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def score(model: Baseline, records: list[dict]) -> dict:
    test = [r for r in records if is_test(r["id"])]
    texts = [issue_text(r["title"], r["body"]) for r in test]
    type_pred = model.type_model.predict(texts)
    prio = [r for r in test if r.get("priority")]
    prio_pred = model.priority_model.predict([issue_text(r["title"], r["body"]) for r in prio])
    y_t = [r["type"] for r in test]
    y_p = [r["priority"] for r in prio]
    return {
        "type_accuracy": round(accuracy_score(y_t, type_pred), 4),
        "type_macro_f1": round(f1_score(y_t, type_pred, average="macro"), 4),
        "priority_accuracy": round(accuracy_score(y_p, prio_pred), 4),
        "priority_macro_f1": round(f1_score(y_p, prio_pred, average="macro"), 4),
        "test_issues": len(test),
        "test_issues_with_priority": len(prio),
    }


def check(metrics: dict, thresholds: dict) -> list[str]:
    return [
        f"{name}: {metrics[name]:.3f} < {minimum:.3f}"
        for name, minimum in thresholds.items()
        if metrics[name] < minimum
    ]


def main() -> int:
    model = Baseline.load(ROOT / "model")
    metrics = score(model, load_dataset(ROOT / "data" / "issues.jsonl"))
    thresholds = tomllib.loads((ROOT / "eval" / "thresholds.toml").read_text())["minimum"]
    failures = check(metrics, thresholds)

    out = ROOT / "reports"
    out.mkdir(exist_ok=True)
    (out / "eval.json").write_text(json.dumps({"metrics": metrics, "failures": failures}, indent=2))
    rows = "\n".join(f"| {k} | {v} | {thresholds.get(k, '')} |" for k, v in metrics.items())
    status = "FAILED" if failures else "passed"
    (out / "eval.md").write_text(
        f"### Eval gate {status}\n\n| metric | value | minimum |\n|---|---|---|\n{rows}\n"
    )
    print(json.dumps(metrics, indent=2))
    for f in failures:
        print(f"BELOW THRESHOLD  {f}", file=sys.stderr)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
