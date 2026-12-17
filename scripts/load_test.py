"""Send held-out issues to a running instance and report latency and answer sources.

uv run python scripts/load_test.py http://localhost:8000 --requests 60 --concurrency 6
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.baseline import is_test, load_dataset  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


async def main(base: str, n: int, concurrency: int) -> dict:
    issues = [r for r in load_dataset(ROOT / "data" / "issues.jsonl") if is_test(r["id"])][:n]
    sem = asyncio.Semaphore(concurrency)
    latencies: list[float] = []
    sources: Counter = Counter()
    errors = 0

    async with httpx.AsyncClient(base_url=base, timeout=60) as client:

        async def one(issue: dict) -> None:
            nonlocal errors
            async with sem:
                started = time.perf_counter()
                try:
                    r = await client.post(
                        "/triage", json={"title": issue["title"], "body": issue["body"]}
                    )
                    r.raise_for_status()
                    sources[r.json()["source"]] += 1
                except httpx.HTTPError:
                    errors += 1
                latencies.append(time.perf_counter() - started)

        wall = time.perf_counter()
        await asyncio.gather(*(one(i) for i in issues))
        wall = time.perf_counter() - wall

    latencies.sort()
    return {
        "requests": len(latencies),
        "errors": errors,
        "p50_s": round(statistics.median(latencies), 3),
        "p95_s": round(latencies[int(len(latencies) * 0.95) - 1], 3),
        "max_s": round(latencies[-1], 3),
        "wall_s": round(wall, 1),
        "sources": dict(sources),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("base")
    p.add_argument("--requests", type=int, default=60)
    p.add_argument("--concurrency", type=int, default=6)
    a = p.parse_args()
    print(json.dumps(asyncio.run(main(a.base, a.requests, a.concurrency)), indent=2))
