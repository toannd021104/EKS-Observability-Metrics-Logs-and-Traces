---
title: "4.4 Distinguish autoscaling resource metrics from monitoring"
weight: 40
---

## Why a working Grafana panel does not fix HPA

Metrics Server pulls recent kubelet CPU/memory resource measurements over authenticated HTTPS and exposes the aggregated `metrics.k8s.io` API. HPA reads that API in its control loop; this is neither a Prometheus query nor a long-term metrics store. HPA and `kubectl top` consume that API. Prometheus stores monitoring samples behind its own query API; installing it does not automatically provide the HPA resource API. A Prometheus adapter/custom metric design is another architecture, not part of this lab's default HPA path.

```bash
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top pods -n orders
kubectl get --raw /apis/metrics.k8s.io/v1beta1/namespaces/orders/pods
```

If the APIService is absent, that is an expected missing dependency on a new cluster. Resolve the compatible EKS Metrics Server add-on with `describe-addon-versions`, inspect its schema and install it once. Do not simultaneously install the add-on and a Helm copy. The workshop's `scripts/install-metrics-server.py` records the chosen version and waits for ACTIVE.

```bash
.local/venv/bin/python scripts/install-metrics-server.py
kubectl top pods -n orders
kubectl apply -f labs/app/hpa.yaml
kubectl describe hpa orders-api -n orders
```

Expected: numeric samples, a known CPU target and scaling bounded to 2–3 replicas. The Deployment sets CPU requests; HPA utilization is usage relative to requests. `<unknown>` is a collection/API/request-definition problem to diagnose, not proof of low load. The app does not generate sustained CPU work from ordinary low-rate requests, so do not claim that installing this HPA proves an actual scale-out.

The [Kubernetes resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) describes why this short-lived data feed is different from historical monitoring. For a transfer task, explain what must change if scaling on orders-per-second rather than CPU. Delete the optional HPA before fault experiments to keep replica behavior predictable.
