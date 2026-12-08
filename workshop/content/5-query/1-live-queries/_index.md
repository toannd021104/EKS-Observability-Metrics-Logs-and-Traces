---
title: "5.1 Query recent logs, metrics and contributors"
weight: 10
---

## Logs: isolate a failed request before broadening the search

Generate `POST /orders?fail=1` through the existing local port-forward, then select only the application log group and the last 15 minutes in Logs Insights:

```text
fields @timestamp, data.service, data.route, data.severity, data.trace_id, kubernetes.pod_name
| filter data.severity = "ERROR"
| sort @timestamp desc
| limit 50
```

Expected: error records from both the failed inventory span and the API's downstream exception. Filter the selected `data.trace_id` to correlate them. These are structured fields produced by the supplied merge configuration, not universal CloudWatch field names. Start with `fields @message | limit 5` if your records differ. See [Logs Insights syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html).

```text
filter data.service = "orders-api"
| stats count(*) as logged_requests by bin(1m), data.severity
```

This counts emitted log events in the selected range. It is not a request-rate SLO if records were sampled, dropped or emitted multiple times per request.

The current Console may call this navigation area **Log Analytics**. Select the Logs Insights QL engine for these examples; the query language is not Metrics Insights SQL.

## Metrics Insights and Metric Math

In the CloudWatch metric query editor, while the native profile has recent data:

```sql
SELECT AVG(node_cpu_utilization)
FROM SCHEMA("ContainerInsights", ClusterName, InstanceId, NodeName)
WHERE ClusterName = 'YOUR_CLUSTER_NAME'
GROUP BY NodeName
```

The `SCHEMA` clause selects the exact node-level dimension set so a cluster-only aggregate is not grouped into an `Other` node. Replace the quoted cluster name with `CLUSTER_NAME`; the file `labs/queries/metrics-insights.sql` records the template. Discover the actual available series/dimensions first. Metrics Insights is SQL-like but is not the Logs Insights engine. [AWS syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-metrics-insights-querylanguage.html) defines available operations.

For a bounded application error ratio in Prometheus/AMP mode:

```promql
sum(rate(orders_http_requests_total{service="orders-api",status="500"}[2m]))
/
clamp_min(sum(rate(orders_http_requests_total{service="orders-api"}[2m])), 0.001)
```

For CloudWatch Metric Math, use `100 * m_errors / m_requests` only after you have comparable count series with the same period/population and a nonzero denominator. The supplied native alarm module has an error count but **no authoritative request-count metric**; do not present an error ratio from that count alone. Filling all missing values with zero can hide a collector outage.

## Contributor Insights and dashboards

`labs/queries/contributor-rule.json` groups structured business error logs by `data.service`. Create it in CloudWatch **Contributor Insights → Create rule → Custom rule**, replace the log-group placeholder, enable it and generate fresh errors. Expected: a ranked service contribution over the interval, not a root-cause conclusion. Service keys are bounded; avoid request IDs as contributors unless the privacy/cost implications are intentional.

The Terraform alerts module adds a CloudWatch dashboard; `grafana-orders.json` supplies the Prometheus view. Label panels with units and denominators. A previously populated CloudWatch panel may show old data after switching modes: inspect the latest timestamp before calling collection healthy.

## Inspect the reference execution

![Reference execution](log-correlation-record.png "Recorded actual Logs Insights API results rendered for readability; this is an execution record, not a Console screenshot.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
