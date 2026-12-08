---
title: "9.2 Diagnose the pipeline before changing permissions"
weight: 20
---

## Follow the first missing observation

| Symptom | Distinguish these causes | Diagnostic observation | Continue when |
| --- | --- | --- | --- |
| No application logs | App emitted nothing / tail path wrong / export failed | `kubectl logs`, CRI mount, Fluent Bit input/output diagnostics | A new known request appears in the right group |
| Logs without metadata | Tag mismatch / API RBAC / API connectivity | Rendered prefix, ServiceAccount and Kubernetes filter errors | Pod/container/namespace fields match the producer |
| No journal records | Wrong volatile/persistent path / unit inactive / no new messages | Node OS path and journalctl for kubelet/containerd | A new matching journal record is delivered |
| CloudWatch metrics absent | Agent config / export IAM / wrong Region / no current points | Add-on health, agent logs, current metric timestamps | Current cluster-labeled samples exist |
| ServiceMonitor but no target | Namespace/label/port selector mismatch | Prometheus CR selectors and Service labels | The expected app target is UP |
| `kubectl top` fails | Metrics API missing / kubelet access / request definitions | APIService and raw resource API | Numeric resource samples are returned |
| AMP empty | Failed scrape / failed SigV4 / wrong workspace / queue backlog | Local series, remote-write metrics and AMP query | A current remote series is returned |
| Trace missing inventory | No request hop / missing propagation / sampling / export | Business response, trace IDs in both logs, collector logs | Parent/child spans for the same request exist |
| CA alarm silent | Old event / filter mismatch / wrong shape / no ingestion | Actual record, TestMetricFilter, metric point then history | Each stage is independently observed |
| OAM no source | Wrong Region / sink policy / source link / viewer IAM | Link and sink details plus allowed source resource | A known recent source record is queryable |
| Archive empty | No new logs / subscription denied / Firehose buffer/error | Generate a marker; inspect delivery stream metrics | A newly delivered object decodes into rows |

A timeout is an observation about time, not automatically an IAM denial. An AccessDenied is stronger evidence about an identity/action but still requires the exact principal, resource and policy boundary. Never repair telemetry by adding administrator privileges to all node roles.

Record one disconfirming observation before settling on a root cause. For example, if both services log the same trace ID and inventory records an exception, a claim that DNS prevented the request from reaching inventory is inconsistent with the evidence.

Restore the successful business POST after every fix. Preserve sensitive raw diagnostics locally and publish only intentionally sanitized screenshots/evidence.
