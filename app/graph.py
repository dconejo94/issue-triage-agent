"""The triage agent as a LangGraph graph.

baseline ──(confident, or LLM off / breaker open)──> END
    │
    └──(unsure)──> llm_refine ──> END   (on timeout or error: keep the baseline answer)
"""

from __future__ import annotations

import asyncio
import time
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.baseline import Baseline
from app.breaker import CircuitBreaker
from app.config import Settings
from app.llm import LLMClient
from app.metrics import LLM_CALLS, LLM_LATENCY


class TriageState(TypedDict, total=False):
    title: str
    body: str
    type: str
    priority: str
    confidence: float
    source: str  # baseline | llm | baseline_fallback


def build_graph(
    baseline: Baseline, llm: LLMClient | None, breaker: CircuitBreaker, settings: Settings
):
    def run_baseline(state: TriageState) -> TriageState:
        p = baseline.predict(state["title"], state.get("body", ""))
        return {
            "type": p.type,
            "priority": p.priority,
            "confidence": min(p.type_confidence, p.priority_confidence),
            "source": "baseline",
        }

    def route(state: TriageState) -> str:
        if llm is None or state["confidence"] >= settings.confidence_threshold:
            return END
        if not breaker.allow():
            LLM_CALLS.labels("skipped_breaker_open").inc()
            return END
        return "llm_refine"

    async def llm_refine(state: TriageState) -> TriageState:
        call = llm.label(state["title"], state.get("body", ""), state["type"], state["priority"])
        timeout = settings.llm_timeout_s or None
        started = time.perf_counter()
        try:
            labels = await asyncio.wait_for(call, timeout=timeout)
        except Exception as exc:  # timeout, provider error, bad output: degrade, don't fail
            breaker.record_failure()
            outcome = "timeout" if isinstance(exc, TimeoutError) else "error"
            LLM_CALLS.labels(outcome).inc()
            return {"source": "baseline_fallback"}
        finally:
            LLM_LATENCY.observe(time.perf_counter() - started)
        breaker.record_success()
        LLM_CALLS.labels("ok").inc()
        return {"type": labels.type, "priority": labels.priority, "source": "llm"}

    g = StateGraph(TriageState)
    g.add_node("baseline", run_baseline)
    g.add_node("llm_refine", llm_refine)
    g.add_edge(START, "baseline")
    g.add_conditional_edges("baseline", route, ["llm_refine", END])
    g.add_edge("llm_refine", END)
    return g.compile()
