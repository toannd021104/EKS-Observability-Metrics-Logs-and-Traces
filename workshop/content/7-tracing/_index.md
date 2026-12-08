---
title: "7. Trace the business request across services"
weight: 70
---

## Why logging two exceptions does not show the call structure

A trace groups spans under a common trace ID and records parent/child relationships and timing. The supplied API creates a server span, a client span for the inventory request and a propagated W3C `traceparent`; inventory extracts it and creates its own server span. The AWS X-Ray-compatible ID generator supplies trace IDs accepted by the selected export path.

![Manual instrumentation and trace-only collector](tracing.svg "Both services export spans to the same trace-only ADOT Deployment; the API-to-inventory HTTP call carries W3C context separately.")

`labs/adot/collector.yaml` uses an OTLP gRPC receiver, memory limiter, batch processor and `awsxray` exporter. It has **no metrics or logs pipeline**. Its AWS role has X-Ray write operations, not CloudWatch logs/AMP rights. The app logs correlation fields to stdout, and Fluent Bit handles them independently.

```bash
source scripts/env.sh
kubectl rollout status deployment/adot -n observability --timeout=180s
curl -sS -X POST 'http://127.0.0.1:8080/orders?fail=1'
kubectl logs deployment/adot -n observability --tail=40
```

Copy the response's `trace_id`. In **CloudWatch/X-Ray → Traces**, select the current Region/time range and find the corresponding request. `scripts/query-trace.py TRACE_ID` converts the W3C hexadecimal form to X-Ray's `1-<8>-<24>` format and retrieves segments. A screenshot with an old trace is not proof that your current export works.

```bash
.local/venv/bin/python scripts/query-trace.py YOUR_32_HEX_TRACE_ID
```

Expected: the trace includes both service names, the client/server relationship and the injected inventory error. Batch flush, ingestion and sampling introduce delay. The SDK uses parent-based sampling at ratio 1 for this small lab; production should choose a deliberate rate or sampling strategy. A trace missing one service can result from missing propagation, sampling, export errors or a request that never reached that process. Test these hypotheses separately.

## Correlate without claiming an automatic join

Filter `data.trace_id` in Logs Insights to find both service records; inspect the error-rate change in Prometheus over the same interval; then inspect span timing. A trace ID is the precise log/trace key. The metric series uses bounded service/route/status labels and a time window, so the metric correlation is contextual—not a unique per-request join. No custom Grafana exemplar or one-click CloudWatch trace link is implemented. The trace collector also has no Kubernetes-attributes processor: Hosted in fields and automatic Console log links can be empty. Adding Pod/node context needs explicit resource attributes or a configured enrichment processor with reviewed RBAC; deploying a collector on EKS does not add that context by itself.

For latency analysis, call `/orders?downstream_delay=1` and compare the client and inventory spans against the successful baseline. The aggregate p95 is not the latency of that exact request. Read [OpenTelemetry Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) and [ADOT/X-Ray integration](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-adot.html). This workshop uses OTel/ADOT rather than introducing a new dependency on the legacy X-Ray SDK/daemon.

## Inspect the reference execution

![Reference execution](xray-services-live.png "Actual CloudWatch/X-Ray service summaries from the running two-service workload.")

![Reference execution](xray-trace-live.png "Actual X-Ray trace detail: Orders server span, inventory client subsegment and inventory server span for the same failed request.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
