---
title: "3.1 Enable and interpret control-plane logs"
weight: 10
---

## Five producers answer different questions

| EKS type | What it helps explain | Interpretation limit |
| --- | --- | --- |
| `api` | API server operation and processing | Not the application's HTTP API log |
| `audit` | Kubernetes API requests and authorization context | May contain sensitive object details; not a universal compliance ledger |
| `authenticator` | AWS IAM authentication mapping | Authentication success does not imply Kubernetes authorization |
| `controllerManager` | Managed controller reconciliation | Not the worker kubelet journal |
| `scheduler` | Scheduling decisions and failures | A scheduling failure can originate in resource constraints or placement rules |

In **EKS → Clusters → your cluster → Observability**, inspect control-plane logging. Terraform enabled all five; the equivalent command for a currently disabled cluster is:

```bash
source scripts/env.sh
aws eks update-cluster-config --name "$CLUSTER_NAME" --logging '{"clusterLogging":[{"types":["api","audit","authenticator","controllerManager","scheduler"],"enabled":true}]}'
aws eks wait cluster-active --name "$CLUSTER_NAME"
aws eks describe-cluster --name "$CLUSTER_NAME" --query 'cluster.logging.clusterLogging'
```

The update is asynchronous. Enabling a type starts managed delivery; it does not backfill arbitrary historical log files. If Terraform manages the setting, keep HCL consistent so a future apply does not reverse a manual experiment. See [AWS control-plane logging](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html).

## Generate and find an API observation

```bash
kubectl get pods -n orders
aws logs describe-log-streams --log-group-name "/aws/eks/$CLUSTER_NAME/cluster" --order-by LastEventTime --descending --limit 10
```

In CloudWatch Logs Insights, select `/aws/eks/<your-cluster>/cluster`, a recent time window, and run:

```text
fields @timestamp, @logStream, verb, objectRef.resource, user.username
| filter @logStream like /audit/
| sort @timestamp desc
| limit 30
```

Expected: audit records relevant to Kubernetes API activity, not necessarily one immediately visible record for every command. Compare timestamps and resource fields. Inspect streams for the other enabled types; low activity and service delivery latency can explain temporary absence. A missing group after the cluster reports enabled warrants inspection of KMS/service delivery and the exact Region before another enable request.

## Inspect the reference execution

![Reference execution](control-streams-live.png "Actual CloudWatch Console streams for the enabled control-plane types. Stream counts and suffixes are dynamic.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
