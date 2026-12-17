import pytest

from app.baseline import Baseline


@pytest.fixture(scope="session")
def model_dir(tmp_path_factory):
    """Train a tiny model once so tests don't depend on a prebuilt artifact."""
    records = [
        {"id": i, "title": t, "body": b, "type": ty, "priority": pr}
        for i, (t, b, ty, pr) in enumerate(
            [
                ("kubelet crashes on startup", "panic: nil pointer", "bug", "high"),
                ("scheduler panics with nil pointer", "stack trace attached", "bug", "high"),
                ("apiserver crash after upgrade", "panic in handler", "bug", "high"),
                ("add flag to configure timeout", "would be nice to have", "feature", "low"),
                ("support custom metrics in HPA", "feature request", "feature", "low"),
                ("proposal: new field for pods", "enhancement", "feature", "low"),
                ("typo in the README", "docs fix", "docs", "medium"),
                ("documentation for kubectl apply is outdated", "docs page", "docs", "medium"),
                ("missing docs for the new api", "please document", "docs", "medium"),
                ("how do I configure ingress?", "question about setup", "question", "low"),
                ("how can I debug a pending pod?", "help wanted", "question", "low"),
                ("question about cluster networking", "how does it work", "question", "low"),
            ]
            * 3
        )
    ]
    for i, r in enumerate(records):
        r["id"] = i
    d = tmp_path_factory.mktemp("model")
    Baseline.train(records).save(d)
    return d
