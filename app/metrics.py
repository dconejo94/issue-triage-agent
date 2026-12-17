from prometheus_client import Counter, Histogram

TRIAGE_REQUESTS = Counter(
    "triage_requests_total", "Issues triaged, by where the final answer came from", ["source"]
)
LLM_CALLS = Counter("triage_llm_calls_total", "LLM calls, by outcome", ["outcome"])
LLM_LATENCY = Histogram(
    "triage_llm_latency_seconds",
    "LLM call latency",
    buckets=(0.1, 0.25, 0.5, 1, 2, 3, 5, 10, 30),
)
REQUEST_LATENCY = Histogram(
    "triage_request_latency_seconds",
    "End-to-end /triage latency",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 10, 30),
)
