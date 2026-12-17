# issue-triage-agent

An agent that labels GitHub issues by **type** (bug, feature, docs, question) and
**priority** (high, medium, low), built and operated like a production service:
CI that blocks merges when accuracy drops, deploys with automatic rollback, metrics,
a runbook, and a postmortem from a failure drill.

```bash
curl -X POST localhost:8000/triage -H 'content-type: application/json' \
  -d '{"title": "kubelet panics with nil pointer after upgrade", "body": "stack trace attached"}'
# {"type":"bug","priority":"medium","confidence":0.382,"source":"baseline","version":"…"}
```

## How it works

```mermaid
flowchart LR
    A[POST /triage] --> B[Baseline: TF-IDF + logistic regression]
    B -->|confident| E[Answer]
    B -->|unsure| C{LLM breaker closed?}
    C -->|no| E
    C -->|yes| D[LLM second opinion, 2 s timeout]
    D -->|ok| E
    D -->|timeout or error| F[Keep baseline answer] --> E
```

- The agent is a small [LangGraph](https://github.com/langchain-ai/langgraph) graph
  (`app/graph.py`). The baseline is always available, cheap and deterministic.
- When the baseline is unsure, an LLM (OpenAI or Azure OpenAI) reviews its guess.
- If the LLM is slow or failing, the request still gets an answer: a timeout falls back to
  the baseline, and a circuit breaker stops calling the LLM after repeated failures.

## Results

Scored on a fixed held-out split (20% of issues, chosen by a hash of the issue number):

| | Accuracy | Macro-F1 | Test issues |
|---|---|---|---|
| Type | 0.81 | 0.76 | 340 |
| Priority | 0.72 | 0.58 | 149 |

Priority is the harder problem: few issues carry a priority label and "medium" vs "low" is
often a judgment call. The CI gate holds both scores at their current level
(`eval/thresholds.toml`).

## Operations

| What | Where |
|---|---|
| CI: lint, tests, **eval gate**, container build and smoke test | `.github/workflows/ci.yml` |
| Deploy to Azure Container Apps on green `main`, smoke test, auto-rollback | `.github/workflows/deploy.yml` |
| One-click rollback to any earlier image | `.github/workflows/rollback.yml` |
| Health, readiness (with breaker state), version, Prometheus metrics | `app/main.py` |
| Runbook for on-call | [`docs/runbook.md`](docs/runbook.md) |
| Postmortem: slow LLM drill | [`docs/postmortems/2026-12-15-slow-llm-drill.md`](docs/postmortems/2026-12-15-slow-llm-drill.md) |

Images are tagged with the commit SHA and pushed to GHCR. The deploy job logs in to Azure
with OIDC (no stored passwords) and only runs when the repository variable
`DEPLOY_ENABLED` is `true`, so forks and this repo stay green without a cloud account.

## Run it

```bash
uv sync
uv run python scripts/train.py      # trains in a few seconds
uv run python scripts/eval.py       # scores the held-out split
uv run uvicorn app.main:app --reload
```

Or with Docker:

```bash
docker compose up --build
scripts/smoke_test.sh http://localhost:8000
```

To use an LLM, copy `.env.example` to `.env` and set `LLM_PROVIDER=openai` and
`OPENAI_API_KEY`. To rehearse an outage, set `LLM_PROVIDER=fake` and
`FAKE_LLM_LATENCY_MS=8000`, then run `scripts/load_test.py`.

## Data

`data/issues.jsonl` holds 1,547 public issues from
[kubernetes/kubernetes](https://github.com/kubernetes/kubernetes) that maintainers had
already labeled with `kind/*` and `priority/*`. Each record keeps the issue URL, the title
and the first 600 characters of the body. Rebuild it with `scripts/fetch_issues.py`.

## Next

- Terraform for the Container App, registry access and alert rules.
- Alert on p95 latency (open action item from the drill).
- An LLM eval job on demand, to compare prompts and models against the baseline.
