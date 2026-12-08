---
title: "4.2 Switch to one Prometheus scraper and Grafana"
weight: 20
---

## Why a different backend changes the operating model

Prometheus pulls numeric samples from discovered targets and stores time series. kube-prometheus-stack supplies an operator, Prometheus, Alertmanager, kube-state-metrics, Node Exporter and Grafana. It is not merely a Grafana skin over CloudWatch. In EKS, managed scheduler/controller-manager/etcd metrics endpoints are not exposed like self-managed control-plane hosts; the supplied values disable those targets.

```bash
source scripts/env.sh
.local/venv/bin/python scripts/metrics-mode.py prometheus
kubectl get pods -n observability
kubectl get servicemonitors -A
kubectl get prometheus -n observability -o yaml
kubectl port-forward --address 127.0.0.1 -n observability svc/obs-prometheus 9090:9090
```

The handoff removes the CW metric add-on first and preserves Fluent Bit. In Prometheus **Status → Targets**, inspect node, kubelet/cAdvisor, KSM and both application targets. A configured target is not necessarily UP. ServiceMonitors must match both the Prometheus selector and the Service labels/port name. This chart uses `release=obs`; the application monitor carries that label too.

After generating business traffic, run:

```promql
sum by (service, status) (rate(orders_http_requests_total[2m]))
```

The result needs two or more recent scrapes; no series may mean no matching target, no requests or too little range. `sum by(service)` prevents Pod replicas from appearing as separate business totals. Never add trace IDs as metric labels.

In another terminal, expose Grafana locally:

```bash
kubectl port-forward --address 127.0.0.1 -n observability svc/obs-grafana 3000:80
```

Retrieve the **generated** admin password from the `obs-grafana` Secret locally; do not paste it into reports or screenshots. The default username is admin. Import `labs/queries/grafana-orders.json` through **Dashboards → New → Import**, choose the local Prometheus data source if requested, then inspect request rate/error ratio/p95 duration. This dashboard's p95 uses histogram buckets and is an estimate.

Prometheus/Grafana/Alertmanager storage is ephemeral in this lab, with a two-hour retention limit. A Pod replacement can lose local history. Production needs storage, HA, backup, query controls and upgrade ownership. Source: [Prometheus overview](https://prometheus.io/docs/introduction/overview/).

## Inspect the reference execution

![Reference execution](prometheus-targets-live.png "Actual Prometheus target UI from the deployed EKS workload.")

![Reference execution](grafana-orders-live.png "Actual Grafana dashboard querying the deployed Prometheus. The interval includes controlled faults, not a production SLO measurement.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
