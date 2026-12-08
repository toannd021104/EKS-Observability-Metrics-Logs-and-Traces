---
title: "1.1 Select collectors without duplicating ingestion"
weight: 10
---

## Why installations must have an owner

The CloudWatch Observability add-on can install several collection features. Version 8.x also enables OTLP and ServiceMonitor/PodMonitor scraping by default. Installing its defaults alongside kube-prometheus-stack and an ADOT receiver can duplicate metrics, traces or listeners. See the [current AWS defaults](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/install-CloudWatch-Observability-EKS-addon.html).

This workshop uses a deliberate split:

| Capability | CloudWatch mode | Prometheus mode | AMP mode |
| --- | --- | --- | --- |
| Container/node logs | Standalone Fluent Bit | Same DaemonSet | Same DaemonSet |
| Infrastructure metrics | CloudWatch Agent / classic enhanced Container Insights | kube-prometheus-stack | The same Prometheus scraper with remote_write |
| Application `/metrics` | Not collected in this profile | Prometheus | Same scrape, sent to AMP |
| Traces | ADOT trace-only Deployment | Same | Same |
| HPA CPU/memory | Metrics Server, separate optional dependency | Same | Same |
| Kubernetes object state | Add-on-owned needs reviewed; this profile disables its KSM | Chart-owned kube-state-metrics | Same chart-owned exporter |

AMP mode keeps **two hours of local Prometheus data** and exports to AMP. This duplicates storage intentionally; it does not add a second scraper. Local Grafana continues to query local Prometheus unless you separately configure an AMP data source and query identity. An AMP query lesson proves remote storage independently.

`labs/cloudwatch-config.json` explicitly disables add-on Fluent Bit, Application Signals, OTLP, Prometheus monitor scraping, OTel Container Insights, KSM and GPU exporters. Standalone Fluent Bit remains active when the metric add-on is removed. This is a teaching choice; a production design may consolidate collectors after reviewing every pipeline.

## Inspect the state transition

```bash
source scripts/env.sh
kubectl get daemonsets,deployments -A
helm list -A
aws eks list-addons --cluster-name "$CLUSTER_NAME"
```

Expected: you can identify one owner for each signal, not merely count Pods. After the native lesson, `scripts/metrics-mode.py prometheus` removes the CW add-on and waits before introducing Prometheus. The reverse switch uninstalls the Prometheus release first. Logs and traces are independently owned.

For a transfer exercise, propose an ADOT Prometheus-receiver design. Name the existing scrape jobs you would remove and how you would preserve Kubernetes discovery, relabeling and authentication. Adding that receiver to this lab without removing equivalent jobs is not an accepted solution.
