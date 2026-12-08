---
title: "1. Explain the telemetry architecture"
weight: 10
---

## Problem: one symptom can have several causes

An HTTP 500 can follow an inventory exception, failed DNS, a timeout, a denied connection or no ready backend. A restart may be an intentional process exit, an OOM kill or a liveness failure. Collecting more data is useful only if it lets you test competing explanations.

**Logs** record discrete events and their context. **Metrics** aggregate measurements over time under a bounded label/dimension set. **Traces** connect timed spans of a sampled operation across process boundaries. A Kubernetes Event is an API object describing an observed state transition; it is not automatically a durable application log.

| Signal | Producer | Collection method | Storage/query | What it cannot establish alone |
| --- | --- | --- | --- | --- |
| Control-plane logs | Managed EKS API/audit/authenticator/controllers/scheduler | EKS service delivery | CloudWatch Logs / Logs Insights | Which application dependency returned an error |
| Application logs | Python process stdout/stderr | CRI files → Fluent Bit tail | CloudWatch application group | Reliable request latency distribution |
| Node logs | kubelet/containerd/kernel journal | Fluent Bit systemd inputs | dataplane and host groups | Every event before collection started |
| Kubernetes Events | Kubernetes components | API watch → event-watcher stdout → Fluent Bit | application group | An exactly-once historical event ledger |
| Infrastructure metrics | kubelet/cAdvisor; object-state exporters | Selected CW or Prometheus profile | CloudWatch or Prometheus/AMP | Full causal explanation of a failed request |
| Application metrics | `/metrics` in both services | Prometheus scrape in prom/AMP mode | PromQL / Grafana | Identity of every failed request |
| Spans | OpenTelemetry SDK | OTLP → ADOT → X-Ray | X-Ray trace retrieval | Unsampled requests or logs never emitted |

Read [Kubernetes logging](https://kubernetes.io/docs/concepts/cluster-administration/logging/), [resource metrics](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) and [ADOT/X-Ray](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-adot.html).

## Architecture and ownership

![The implementation paths](overview.svg "Managed AWS backends are outside the worker VPC. OTLP inside the lab is plaintext; AWS API export uses TLS and AWS credentials.")

The current [ADOT getting-started guide](https://aws-otel.github.io/docs/getting-started/collector) recommends CloudWatch Agent for exporting to AWS destinations. This workshop deliberately keeps a trace-only ADOT gateway to expose its processing stages and satisfy the ADOT exercise. A consolidated native alternative must remove that gateway/export path before enabling equivalent CloudWatch-agent OTLP ingestion; this lab is not a claim that separate ADOT is AWS's current default recommendation.

The recurring business path is `POST /orders → POST /reserve`. Each process logs its service, route, severity, trace ID and span ID. Counters group by service, route and status; trace IDs and order IDs stay out of metric labels because those dimensions grow with traffic.

Collection, processing, storage, query, visualization and alerting are separate responsibilities. Fluent Bit enriches records, buffers them and calls `PutLogEvents`; CloudWatch stores them; Logs Insights scans a selected time range; a metric filter produces a numerical time series; an alarm evaluates that series. A successful collector Pod does not prove any later stage worked.

## Prove the mental model

Before provisioning, draw the path of one error log and one slow request span. Identify the producer, transport, AWS identity, destination and expected observation at each boundary. Check your path against the table above. A path that sends managed control-plane logs through Fluent Bit is incorrect.

Continue to [collection modes](1-modes/_index.md) before installing anything.
