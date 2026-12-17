"""TF-IDF + logistic regression baseline. Cheap, deterministic, always available."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


def issue_text(title: str, body: str) -> str:
    # The title carries most of the signal, so it counts twice.
    return f"{title}\n{title}\n{body}"


def is_test(issue_id: int, test_share: float = 0.2) -> bool:
    """Stable train/test split: the same issue always lands on the same side."""
    digest = hashlib.sha256(str(issue_id).encode()).digest()
    return digest[0] / 255 < test_share


def load_dataset(path: str | Path) -> list[dict]:
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def _pipeline() -> Pipeline:
    return Pipeline(
        [
            ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
            ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]
    )


@dataclass
class Prediction:
    type: str
    type_confidence: float
    priority: str
    priority_confidence: float


class Baseline:
    def __init__(self, type_model: Pipeline, priority_model: Pipeline, meta: dict):
        self.type_model = type_model
        self.priority_model = priority_model
        self.meta = meta

    @classmethod
    def train(cls, records: list[dict]) -> Baseline:
        train = [r for r in records if not is_test(r["id"])]
        prioritized = [r for r in train if r.get("priority")]
        type_model = _pipeline().fit(
            [issue_text(r["title"], r["body"]) for r in train], [r["type"] for r in train]
        )
        priority_model = _pipeline().fit(
            [issue_text(r["title"], r["body"]) for r in prioritized],
            [r["priority"] for r in prioritized],
        )
        meta = {"train_type": len(train), "train_priority": len(prioritized)}
        return cls(type_model, priority_model, meta)

    def predict(self, title: str, body: str) -> Prediction:
        text = [issue_text(title, body)]
        tp = self.type_model.predict_proba(text)[0]
        pp = self.priority_model.predict_proba(text)[0]
        ti, pi = tp.argmax(), pp.argmax()
        return Prediction(
            type=str(self.type_model.classes_[ti]),
            type_confidence=float(tp[ti]),
            priority=str(self.priority_model.classes_[pi]),
            priority_confidence=float(pp[pi]),
        )

    def save(self, model_dir: str | Path) -> None:
        d = Path(model_dir)
        d.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.type_model, d / "type.joblib")
        joblib.dump(self.priority_model, d / "priority.joblib")
        (d / "meta.json").write_text(json.dumps(self.meta, indent=2))

    @classmethod
    def load(cls, model_dir: str | Path) -> Baseline:
        d = Path(model_dir)
        return cls(
            joblib.load(d / "type.joblib"),
            joblib.load(d / "priority.joblib"),
            json.loads((d / "meta.json").read_text()),
        )
