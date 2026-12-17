# Runbook: issue-triage-agent

Who this is for: whoever is on call when the triage API misbehaves.
Goal: get correct labels flowing again first, find the root cause second.

## Quick facts

| | |
|---|---|
| Health | `GET /health` (process up), `GET /ready` (model loaded, shows LLM breaker state) |
| Version live | `GET /version` returns the commit SHA |
| Metrics | `GET /metrics` (Prometheus) |
| Deploy | Push to `main` → `ci` → `deploy` (smoke test, auto-rollback on failure) |
| Manual rollback | Actions → **rollback** → enter a previous SHA |
| Kill switch for the LLM | Set `LLM_PROVIDER=none`; the baseline keeps answering |

Key metrics:

- `triage_request_latency_seconds`: end-to-end latency. Target p95 under 2.5 s.
- `triage_requests_total{source}`: `baseline`, `llm`, `baseline_fallback`. A rising
  `baseline_fallback` share means the LLM is failing.
- `triage_llm_calls_total{outcome}`: `ok`, `timeout`, `error`, `skipped_breaker_open`.

## 1. Latency is high

1. `curl $URL/ready`. If `llm_breaker` is `open`, the service already stopped calling
   the LLM and latency should be recovering by itself. Watch for 2 minutes.
2. Check `triage_llm_calls_total{outcome="timeout"}`. Timeouts climbing means the
   provider is slow. Check the provider's status page.
3. If latency stays above target for 10 minutes, turn the LLM off:
   ```bash
   az containerapp update -n $APP -g $RG --set-env-vars LLM_PROVIDER=none
   ```
   Labels come from the baseline only (lower accuracy on unsure issues, no outage).
4. Turn it back on once the provider recovers, and note it in the incident channel.

## 2. Errors (5xx) right after a deploy

1. Compare `GET /version` with the SHA you expected.
2. Roll back: Actions → **rollback** → previous good SHA. The workflow smoke-tests it.
3. Open an issue with the failing SHA and the logs:
   ```bash
   az containerapp logs show -n $APP -g $RG --tail 200
   ```

## 3. `/ready` returns 503

The model files are missing from the image. This should be impossible because the image
trains the model at build time, so treat it as a broken build: roll back, then check the
`docker` job logs of that commit.

## 4. Eval gate fails on a pull request

This is CI doing its job: the change made labels worse on held-out issues.

1. Open the job summary or the `eval-report` artifact to see which metric dropped.
2. Fix the change. Do not lower `eval/thresholds.toml` to get green. If a drop is
   intentional (for example, new label classes), explain it in the PR and get a review.

## 5. Labels look wrong but nothing is erroring

1. Check the `source` share. If almost everything is `baseline_fallback`, the LLM is
   failing quietly (bad key, quota). Fix the secret, or use the kill switch.
2. If the LLM is answering and labels are still off, collect the issue URLs and add them
   to the dataset, then retrain in a PR so the eval gate covers them.

## After any incident

Write a short postmortem in `docs/postmortems/` using the existing one as a template:
what happened, impact, timeline, root cause, and action items with owners.
