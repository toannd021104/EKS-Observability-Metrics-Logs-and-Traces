---
title: "3.3 Preserve Events and observe the real autoscaler"
weight: 30
---

## Events require a separate producer path

Kubernetes Events have limited API retention and may aggregate repeated observations. Fluent Bit does not turn the Kubernetes API into log files by itself. The supplied event watcher lists for a current resourceVersion, watches **new** core/v1 Events, writes compact JSON to stdout, and reconnects on expiry. Its list/watch RBAC covers Events cluster-wide; its log output may contain resource names or operational details.

```bash
source scripts/env.sh
kubectl apply -f .local/rendered/events.yaml
kubectl rollout status deployment/event-watcher -n observability --timeout=120s
kubectl get events -A --sort-by=.metadata.creationTimestamp
```

Expected: the watcher is ready; after a later fault, its stdout and the application log group contain `data.source="kubernetes-event"`. This is a teaching watcher: its resourceVersion is not persisted across Pod restarts, historical records are not replayed, and watch updates can repeat a logical event. Treat it as an operational feed, not an exactly-once audit pipeline.

## Deploy a version-matched Cluster Autoscaler

```bash
kubectl apply -f .local/rendered/autoscaler.yaml
kubectl rollout status deployment/cluster-autoscaler -n kube-system --timeout=180s
kubectl logs deployment/cluster-autoscaler -n kube-system --tail=40
```

The authored image is `v1.35.0` for the 1.35 cluster. If you change cluster minor versions, select the matching autoscaler release and review its RBAC. The Deployment discovers the one tagged workshop ASG. Terraform tags it for discovery and restricts capacity mutations to that tag pair. Scale-down is disabled to avoid disrupting later experiments; scale-up is bounded by the node group's maximum of three. This is not a Karpenter lab. See [AWS autoscaler guidance](https://docs.aws.amazon.com/eks/latest/best-practices/cas.html).

The autoscaler writes klog-style text, which Fluent Bit enriches with `kubernetes.container_name="cluster-autoscaler"`. Container name plus a reviewed error pattern is a better metric-filter boundary than matching every occurrence of the word error across the cluster. Continue to [autoscaler alerting](../../6-alerting/1-autoscaler/_index.md) after logs actually arrive.
