---
title: "4. Understand and collect metrics"
weight: 40
---

## A numerical series needs a producer and a meaning

A kubelet utilization sample, a Kubernetes object-state gauge and an application's request histogram answer different questions. **cAdvisor**, exposed through kubelet endpoints, reports container resource behavior. **kube-state-metrics** watches the API and translates object state such as restart counts and termination reasons. **Node Exporter** exposes host operating-system measurements. None replaces a business metric emitted by the application.

![Metrics producers and separate autoscaling path](metrics.svg "Metrics Server supplies the HPA resource API; Prometheus scrapes monitoring targets into its local TSDB and optionally remote-writes to AMP. The native CloudWatch alternative is shown in the overview. Pod placement is illustrative.")

| Scope | Example measurement | Producer / interpretation |
| --- | --- | --- |
| Cluster | Ready-node count, pending Pods, API errors | Aggregate KSM object state and accessible API-server metrics; distinguish absent samples from zero |
| Node | CPU, memory, filesystem and network | Kubelet/cAdvisor and Node Exporter measure different resource surfaces |
| Pod | Sum of its container usage vs requests/limits | An aggregation decision, not a new independent sensor |
| Container | CPU usage/throttling, working set, restart state | cAdvisor usage plus KSM API state; CPU and byte units differ |
| Application | Request rate, errors and duration | Instrumented counters/histograms at a defined business boundary |

The native path is [CloudWatch Agent and Container Insights](1-cloudwatch/_index.md). After verifying it, switch to [Prometheus/Grafana](2-prometheus/_index.md), then optionally [AMP](3-amp/_index.md). The [HPA lesson](4-resource-api/_index.md) explains why monitoring metrics alone do not make `kubectl top` work.

For every alert, write down its numerator, denominator, unit, labels and aggregation window. CPU usage divided by a limit is different from usage divided by a request, and neither is node saturation. Memory working set is a useful estimate, not a prediction that the next allocation will avoid an OOM.

The CloudWatch mode deliberately does not scrape application `/metrics`; Prometheus/AMP mode does. An empty application-metric dashboard in native mode is expected for this profile, not a reason to install another collector blindly.
