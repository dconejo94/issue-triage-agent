# Postmortem: slow LLM provider stalls every triage request

> **Game-day drill, simulated outage.** No users were affected. The fault was injected
> on purpose with `FAKE_LLM_LATENCY_MS=8000`, and every number below was measured on a
> local Docker run on 2026-12-15 with `scripts/load_test.py` (60 held-out issues,
> 6 concurrent clients).

## Summary

The LLM that gives a second opinion on unsure issues started answering in 8 seconds instead
of under 1. The API waited for it with no timeout, so every request the baseline was unsure
about took 8 seconds, and throughput dropped about 10x. Adding a 2-second timeout with a
baseline fallback and a circuit breaker brought p50 back to 17 ms and capped p95 at 2.1 s.

## Impact (during the drill)

| | Healthy LLM (0.8 s) | Slow LLM, before fix | Slow LLM, after fix |
|---|---|---|---|
| p50 latency | 0.81 s | 8.01 s | 0.017 s |
| p95 latency | 0.87 s | 8.08 s | 2.09 s |
| Time to triage 60 issues | 6.6 s | 64.2 s | 2.3 s |
| Errors | 0 | 0 | 0 |
| Answers from the LLM | 43 of 60 | 43 of 60 | 0 of 60 |

No request failed, which is what made this dangerous: nothing alerted on errors while
the service was effectively down for anyone waiting on it.

## Timeline (drill time)

- **T+0** Fault injected: LLM latency set to 8 s.
- **T+1 min** Load test shows p50 at 8 s. `/ready` still says ready and the breaker is
  closed, because slow calls never counted as failures.
- **T+5 min** Root cause found: `asyncio.wait_for` had `timeout=None` because
  `LLM_TIMEOUT_S=0`.
- **T+15 min** Fix deployed: `LLM_TIMEOUT_S=2`, breaker after 5 failures, 30 s cool-down.
- **T+16 min** Load test: p50 17 ms, breaker `open`, 37 LLM calls skipped.

## Root cause

The LLM call had no timeout. Because 43 of the 60 drill issues (72%) fell below the 0.6
confidence threshold, most traffic went through the slow dependency, and each request
held a worker until the provider answered.

## What went well

- The baseline is always there, so a fallback was a small change, not a redesign.
- Metrics by `source` and by LLM `outcome` made the cause obvious within minutes.

## What went poorly

- No latency alert: the service was "healthy" by every check while answering in 8 s.
- 72% of requests depend on the LLM, which is more than intended.

## Action items

| Action | Status |
|---|---|
| Timeout on every LLM call, fall back to the baseline (`app/graph.py`) | Done |
| Circuit breaker so a slow provider is skipped after 5 failures (`app/breaker.py`) | Done |
| Breaker state on `/ready` and per-outcome LLM metrics (`app/metrics.py`) | Done |
| Default `LLM_TIMEOUT_S` changed from "none allowed" to 2 s | Done |
| Kill switch documented in the runbook (`LLM_PROVIDER=none`) | Done |
| Alert when p95 of `triage_request_latency_seconds` is over 2.5 s for 5 min | Open |
| Tune the confidence threshold so fewer requests need the LLM | Open |
