"""Build the labeled dataset from public kubernetes/kubernetes issues.

Uses the GitHub search API through the `gh` CLI (or GITHUB_TOKEN with httpx).
Each record keeps the source URL so every example can be traced back.
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

REPO = "kubernetes/kubernetes"
TYPE_LABELS = {
    "kind/bug": "bug",
    "kind/feature": "feature",
    "kind/documentation": "docs",
    "kind/support": "question",
}
PRIORITY_LABELS = {
    "priority/critical-urgent": "high",
    "priority/important-soon": "medium",
    "priority/important-longterm": "low",
    "priority/backlog": "low",
}
PAGES = 3
BODY_CHARS = 600
OUT = Path(__file__).resolve().parent.parent / "data" / "issues.jsonl"


def search(query: str, page: int) -> list[dict]:
    out = subprocess.run(
        [
            "gh",
            "api",
            "-X",
            "GET",
            "search/issues",
            "-f",
            f"q={query}",
            "-f",
            "per_page=100",
            "-f",
            f"page={page}",
            "-f",
            "sort=created",
        ],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    return json.loads(out)["items"]


def to_record(it: dict) -> dict | None:
    names = {label["name"] for label in it["labels"]}
    kinds = {TYPE_LABELS[n] for n in names if n in TYPE_LABELS}
    prios = {PRIORITY_LABELS[n] for n in names if n in PRIORITY_LABELS}
    if len(kinds) != 1:  # skip issues with no type or more than one
        return None
    return {
        "id": it["number"],
        "url": it["html_url"],
        "title": it["title"],
        "body": (it.get("body") or "")[:BODY_CHARS],
        "type": kinds.pop(),
        "priority": prios.pop() if len(prios) == 1 else None,
    }


def main() -> None:
    records: dict[int, dict] = {}
    for label in [*TYPE_LABELS, *PRIORITY_LABELS]:
        for page in range(1, PAGES + 1):
            items = search(f'repo:{REPO} is:issue label:"{label}"', page)
            for it in items:
                if (rec := to_record(it)) is not None:
                    records[rec["id"]] = rec
            print(f"{label} page {page}: {len(items)} items", file=sys.stderr)
            if len(items) < 100:
                break
            time.sleep(3)  # stay well under the search rate limit
    OUT.parent.mkdir(exist_ok=True)
    with OUT.open("w") as f:
        for r in sorted(records.values(), key=lambda r: r["id"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"wrote {len(records)} issues to {OUT}", file=sys.stderr)


if __name__ == "__main__":
    main()
