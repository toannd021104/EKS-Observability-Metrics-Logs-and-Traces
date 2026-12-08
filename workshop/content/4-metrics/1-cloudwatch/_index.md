---
title: "4.1 Collect native metrics with Container Insights"
weight: 10
---

## Container Insights is an analysis experience backed by collection

The CloudWatch Agent reads Kubernetes/node/container telemetry and emits the records used for Container Insights. In the selected classic enhanced profile, performance log/embedded-metric processing and published metrics are part of the path. The current AWS guide recommends OTel Container Insights. This lab uses the explicitly selected classic profile and its tested metric contract; an OTel variant needs review of collection ownership, metric names/dimensions and dashboards. Do not simply enable both profiles and assume equivalent, nonduplicated measurements. Do not confuse these performance records with the application's stdout log group. The version-specific add-on also manages operator resources.

```bash
source scripts/env.sh
.local/venv/bin/python scripts/metrics-mode.py cloudwatch
kubectl get daemonsets,deployments,pods -n amazon-cloudwatch
aws eks describe-addon --cluster-name "$CLUSTER_NAME" --addon-name amazon-cloudwatch-observability --query 'addon.{status:status,version:addonVersion,health:health}'
```

Expected: add-on ACTIVE without unresolved health issues and an agent on eligible nodes. In **CloudWatch → Container Insights → EKS**, select the workshop cluster. Wait for a collection and ingestion interval, inspect node CPU/memory, and confirm the current timestamps. Inspect `/aws/containerinsights/<cluster>/performance` separately from `/application`.

The exact values in `labs/cloudwatch-config.json` were chosen to disable competing defaults, not to declare all add-on features undesirable. IRSA is passed using the EKS add-on's `serviceAccountRoleArn`; the documentation distinguishes this from installing the Helm chart without that binding. See [installation and defaults](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/install-CloudWatch-Observability-EKS-addon.html).

```bash
aws cloudwatch list-metrics --namespace ContainerInsights --metric-name node_cpu_utilization
```

Filter the returned dimensions to your cluster before drawing a conclusion. `list-metrics` discovers series metadata, not the latest measured value. For actual values, query the metric or dashboard over the last 15 minutes. In the documented classic contract, `pod_cpu_utilization` uses node CPU capacity as its denominator; the `..._over_pod_limit` metric is different. Likewise, pod memory relative to node capacity differs from pod memory relative to its limit. Do not reuse a threshold without checking that denominator. Use the [AWS metric definitions](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Container-Insights-metrics-EKS.html) to distinguish node/pod utilization, reserved resources and metric dimensions.

If the agent is Running but metrics are absent, check export permission, Region, configuration, node connectivity and ingestion errors. Do not grant the Orders application's service account CloudWatch privileges to repair an agent identity problem.

## Inspect the reference execution

![Reference execution](native-cpu-live.png "Actual CloudWatch GetMetricWidgetImage output from the reference cluster, not a simulated graph; only the short reference collection interval is shown.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
