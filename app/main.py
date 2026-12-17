from __future__ import annotations

import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from pydantic import BaseModel, Field

from app.baseline import Baseline
from app.breaker import CircuitBreaker
from app.config import get_settings
from app.graph import build_graph
from app.llm import build_llm
from app.metrics import REQUEST_LATENCY, TRIAGE_REQUESTS


class IssueIn(BaseModel):
    title: str = Field(min_length=1, max_length=500)
    body: str = Field(default="", max_length=65_000)


class TriageOut(BaseModel):
    type: str
    priority: str
    confidence: float
    source: str
    version: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    app.state.settings = settings
    app.state.breaker = CircuitBreaker(settings.breaker_failures, settings.breaker_cooldown_s)
    try:
        baseline = Baseline.load(settings.model_dir)
    except FileNotFoundError:
        baseline = None  # /ready reports it; /health stays up so the platform can show logs
    app.state.baseline = baseline
    app.state.graph = (
        build_graph(baseline, build_llm(settings), app.state.breaker, settings)
        if baseline
        else None
    )
    yield


app = FastAPI(title="Issue Triage Agent", lifespan=lifespan)


@app.get("/health")
def health():
    """Liveness: the process is up."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Readiness: the model is loaded and the service can answer."""
    if app.state.graph is None:
        raise HTTPException(503, "model not loaded")
    return {"status": "ready", "llm_breaker": app.state.breaker.state}


@app.get("/version")
def version():
    s = app.state.settings
    return {"version": s.git_sha, "llm_provider": s.llm_provider}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/triage", response_model=TriageOut)
async def triage(issue: IssueIn):
    if app.state.graph is None:
        raise HTTPException(503, "model not loaded")
    started = time.perf_counter()
    result = await app.state.graph.ainvoke({"title": issue.title, "body": issue.body})
    REQUEST_LATENCY.observe(time.perf_counter() - started)
    TRIAGE_REQUESTS.labels(result["source"]).inc()
    return TriageOut(
        type=result["type"],
        priority=result["priority"],
        confidence=round(result["confidence"], 3),
        source=result["source"],
        version=app.state.settings.git_sha,
    )
