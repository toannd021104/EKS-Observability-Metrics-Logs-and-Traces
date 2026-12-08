---
title: "6.1 Count autoscaler errors and prove the alarm path"
weight: 10
---

## Avoid an error counter for the wrong producer

The filter requires the real autoscaler container name and a reviewed klog severity-E/F pattern anchored at the start of the message. It matches non-JSON text under `log`; structured application errors use `data.severity` in a separate metric. The module creates `Workshop/EKS/AutoscalerErrors` and `ApplicationErrors`. These dimensionless names are intentionally for **one workshop cluster per account/Region**; reusing the module for several clusters would mix populations. Generalize namespace/dimensions deliberately.

```bash
source scripts/env.sh
export TF_VAR_region="$AWS_REGION" TF_VAR_cluster_name="$CLUSTER_NAME"
terraform -chdir=labs/alerts init
terraform -chdir=labs/alerts plan -out=../../.local/alerts.tfplan
terraform -chdir=labs/alerts apply ../../.local/alerts.tfplan
.local/venv/bin/python scripts/test-metric-filter.py
```

The last helper calls AWS `TestMetricFilter` with clearly labeled synthetic messages. Expected: a matching autoscaler error, a nonmatching INFO record, a nonmatching unrelated container and an INFO line containing the word error, and a matching fatal-F record. This tests filter semantics, **not live autoscaler behavior or ingestion**. Log filters process new events; a query finding an older error does not create a new metric point. [AWS log metrics](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html).

## Produce a genuine, reversible autoscaler error

Keep its IRSA role and project a deliberately invalid-audience token; the SDK should fail before obtaining AWS credentials. The helper temporarily overrides the token-file environment variable, patches only this workshop autoscaler Deployment, waits briefly for logs, and restores the original Pod template in a `finally` block.

```bash
.local/venv/bin/python scripts/autoscaler-fault.py
kubectl rollout status deployment/cluster-autoscaler -n kube-system --timeout=180s
```

Require an actual `InvalidIdentityToken` error to establish the intended failure. A missing role ARN or an unrelated Kubernetes RBAC failure is a different setup problem. The helper sets both the role ARN and token-file override so IRSA environment injection does not accidentally turn this into a missing-role test. Inspect the actual log text and the parsed CloudWatch record. If its error wording is outside the filter, that is a coverage defect to fix with a captured example and a negative test—not a reason to publish a fake event as a real autoscaler failure. Expect an STS/web-identity error and later normal ASG activity after recovery; confirm both.

The static alarm uses Sum over 60 seconds and a threshold above zero. `notBreaching` prevents silence from paging in this teaching setup, but can also hide a failed collection path. Pair error alerting with independent ingestion/collector health in a production design. Multiple error lines are log-event counts, not unique autoscaler incidents.

In CloudWatch **Alarms → your cluster's ca-errors**, inspect state history, metric points and the time of the genuine error. The required proof is source log → matched ingested event → metric → state transition → action. SNS subscriptions require an intentionally selected, confirmed endpoint; the workshop does not send messages to an arbitrary address.

## Inspect the reference execution

![Reference execution](error-metrics-live.png "Actual AWS-rendered metric widget. Counts include controlled reference-run failures and development corrections; this is not an incident-rate estimate.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
