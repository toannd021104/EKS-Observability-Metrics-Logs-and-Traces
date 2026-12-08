---
title: "2.1 Provision a bounded EKS foundation"
weight: 10
---

## Why a known starting point matters

A production cluster can have pre-existing DaemonSets, admission policies and telemetry routes. This lab provisions its own VPC and cluster so a collection failure can be traced to known configuration. It creates no public application load balancer or public Grafana endpoint.

From the repository root, set the Terraform inputs using your public IP. Inspect the resulting file before continuing:

```bash
source scripts/env.sh
export OPERATOR_IP=$(curl -fsS https://checkip.amazonaws.com)
.local/venv/bin/python scripts/write-vars.py "$OPERATOR_IP/32"
terraform -chdir=labs/foundation init
terraform -chdir=labs/foundation plan -var-file=../../.local/foundation.tfvars.json -out=../../.local/foundation.tfplan
terraform -chdir=labs/foundation apply ../../.local/foundation.tfplan
terraform -chdir=labs/foundation output -json > .local/outputs.json
source scripts/env.sh
aws eks update-kubeconfig --name "$CLUSTER_NAME" --kubeconfig "$KUBECONFIG"
kubectl wait --for=condition=Ready nodes --all --timeout=600s
kubectl get nodes -o wide
```

Expected: two Ready AL2023 workers and a usable private node network. The five control-plane logging types are already enabled by Terraform, and the five workshop log groups have seven-day retention and the workshop KMS key. The CLI lesson later shows how to inspect and change logging for a cluster where it was initially disabled; do not create a second cluster.

`write-vars.py` defaults AMP and SSM node experimentation off. Enable them explicitly in `.local/foundation.tfvars.json` if following those optional modules, then plan/apply the update and refresh outputs. Terraform ignores desired-size drift so a real autoscaler can adjust within the configured 2–3 range.

The EKS cluster creator has bootstrap administrator access for this lab. This is broader than a production learner identity. No broad CloudWatch permission is attached to application Pods.

## Verify the provisioning, not just the Terraform exit code

```bash
aws eks describe-cluster --name "$CLUSTER_NAME" --query 'cluster.{status:status,version:version,logging:logging.clusterLogging}'
kubectl get pods -n kube-system
aws logs describe-log-groups --log-group-name-prefix "/aws/eks/$CLUSTER_NAME/"
```

Expected: ACTIVE, the requested version, all five log types enabled, CoreDNS and node networking ready. A Ready node without functional DNS will not support the application baseline. If a quota or permission error interrupted apply, inspect state and the failing resource before retrying; do not switch names to hide partial resources.

See [supported EKS versions](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions-standard.html) and [control-plane delivery](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html). Continue only after the cluster and node observations agree.
