---
title: "6.3 Review anomaly detection, composites and automation"
weight: 30
---

## Different mechanisms, different evidence

The alerts Terraform module includes a static autoscaler alarm, an application error alarm, an application-error anomaly band and a composite `ALARM(ca) OR ALARM(app)`. The composite tests whether either signal is actionable; it does not prove both symptoms have a common cause. The anomaly example needs an adequate history and should not be treated as a deterministic short-lab acceptance gate. See [anomaly detection](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Anomaly_Detection.html) and [composite rules](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Create_Composite_Alarm.html).

CloudWatch alarm-state events independently reach EventBridge. The scoped rule matches only the named ca/app alarms entering ALARM and invokes `labs/alerts/handler.py`. Its Lambda role can write its own log stream, but cannot restart nodes, modify Deployments or change desired capacity. This keeps the first automation experiment observable and reversible.

```bash
source scripts/env.sh
aws logs tail "/aws/lambda/$CLUSTER_NAME-alarm-handler" --since 15m
aws cloudwatch describe-alarm-history --alarm-name "$CLUSTER_NAME-ca-errors" --history-item-type StateUpdate --max-records 10
```

Expected: a current state-change observation with event ID and `action="record-only"`. Check the EventBridge target and Lambda invocation metrics if the alarm changed but no record appears. The rule and permission are separate control points. Duplicate delivery is possible; a real mutating handler would need idempotency, bounds, rate limits, failure handling and rollback.

For a transfer exercise, design a runbook that gathers evidence on Node NotReady without changing cluster state. List permitted APIs and the evidence required before escalation. Only after that design should you consider a bounded remediation. A CPU threshold alone cannot establish that rebooting a host is the correct action.
