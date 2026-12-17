import asyncio

import pytest

from app.baseline import Baseline
from app.breaker import CircuitBreaker
from app.config import Settings
from app.graph import build_graph
from app.llm import FakeLLM, LLMLabels


class BrokenLLM:
    async def label(self, *args):
        raise RuntimeError("provider returned 500")


class OverrideLLM:
    async def label(self, *args):
        return LLMLabels(type="docs", priority="low")


def run(graph, title="something odd happens", body=""):
    return asyncio.run(graph.ainvoke({"title": title, "body": body}))


@pytest.fixture
def baseline(model_dir):
    return Baseline.load(model_dir)


def settings(**kw):
    return Settings(confidence_threshold=1.01, **kw)  # always ask the LLM


def test_no_llm_uses_baseline(baseline):
    g = build_graph(baseline, None, CircuitBreaker(5, 30), settings())
    assert run(g)["source"] == "baseline"


def test_llm_answer_is_used(baseline):
    g = build_graph(baseline, OverrideLLM(), CircuitBreaker(5, 30), settings())
    out = run(g)
    assert (out["source"], out["type"], out["priority"]) == ("llm", "docs", "low")


def test_slow_llm_times_out_and_falls_back(baseline):
    slow = FakeLLM(latency_ms=500)
    g = build_graph(baseline, slow, CircuitBreaker(5, 30), settings(llm_timeout_s=0.05))
    out = run(g)
    assert out["source"] == "baseline_fallback"
    assert out["type"] in {"bug", "feature", "docs", "question"}


def test_errors_open_the_breaker_then_llm_is_skipped(baseline):
    breaker = CircuitBreaker(max_failures=2, cooldown_s=60)
    g = build_graph(baseline, BrokenLLM(), breaker, settings())
    assert run(g)["source"] == "baseline_fallback"
    assert run(g)["source"] == "baseline_fallback"
    assert breaker.state == "open"
    assert run(g)["source"] == "baseline"  # LLM not even tried
