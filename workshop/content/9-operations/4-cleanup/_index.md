---
title: "9.4 Remove resources and verify the boundaries"
weight: 40
---

## Cleanup follows dependencies and retained data

Use only the workshop's state and output-derived resource names. Do not use account-wide delete commands. Capture sanitized evidence before deletion; screenshots of the reference environment do not mean resources remain available.

1. Stop traffic and local port-forwards. Delete the optional HPA, fault namespace and workshop autoscaler/event-watcher RBAC. If a node fault ran, confirm kubelet and Node Ready recovered before teardown.
2. Remove OAM source links in each source account, then destroy the monitoring sink/policy. Delete any organization centralization rule using its recorded rule ARN and the authorized administrator; inspect destination groups separately because replicated data may remain.
3. Destroy the alerts module. That removes filters, alarms, dashboard, SNS topic, EventBridge target/rule, Lambda and its log group. No external SNS endpoint is configured by default.
4. For the archive, delete the subscription **before** emptying storage so new records cannot race with cleanup. Destroy the subscription/Firehose first, then list and explicitly remove workshop bucket objects (raw, curated, errors, Athena results). Inspect unfinished multipart uploads and retain intended query evidence before destroying the remaining module. The dedicated Athena workgroup uses `force_destroy=true` to remove its own queries/history; the S3 bucket still uses `force_destroy=false`.
5. Uninstall the current metrics owner, Fluent Bit, ADOT and business workloads, then delete the workshop EKS add-ons and foundation. Prometheus CRDs and operator-created resources may remain after Helm uninstall; in this dedicated cluster they disappear with cluster deletion. Do not blindly delete shared CRDs on another cluster.

```bash
source scripts/env.sh
kubectl delete -f labs/app/hpa.yaml --ignore-not-found
kubectl delete namespace obs-faults --ignore-not-found
kubectl delete -f .local/rendered/autoscaler.yaml --ignore-not-found
kubectl delete -f .local/rendered/events.yaml --ignore-not-found
terraform -chdir=labs/alerts destroy
```

If an optional module was never applied, inspect `terraform state list` rather than treating its empty state as proof of resource deletion. Keep `TF_VAR_region` and `TF_VAR_cluster_name` from its setup.

For the archive, after verifying the exact output bucket:

```bash
terraform -chdir=labs/archive destroy -target=aws_cloudwatch_log_subscription_filter.app -target=aws_kinesis_firehose_delivery_stream.archive
```

This targeted destroy is intentionally limited to stopping delivery before the full destroy. Empty the exact workshop bucket with `aws s3 rm s3://YOUR_OUTPUT_BUCKET --recursive`, then run full `terraform -chdir=labs/archive destroy`. Bucket `force_destroy=false` prevents accidental silent deletion of retained evidence.

```bash
helm uninstall obs -n observability --wait --ignore-not-found
helm uninstall fluent-bit -n amazon-cloudwatch --wait --ignore-not-found
```

If the CW add-on is installed, delete it with `aws eks delete-addon` and wait until it is absent. The metrics switcher is not a cleanup command because it installs an alternative owner. If CodeBuild was used, wait until its build is terminal, remove only its source bucket objects and destroy `labs/build` with the recorded build variables. The log group/project/role are Terraform-owned. Delete the workshop ECR images explicitly from the output repository; `force_delete=false` blocks silent removal. Then:

```bash
terraform -chdir=labs/foundation destroy -var-file=../../.local/foundation.tfvars.json
terraform -chdir=labs/foundation state list
```

KMS deletion is scheduled with a seven-day waiting period; record PendingDeletion rather than claiming immediate key erasure. Verify EKS/node groups, EC2 workers/EBS, NAT/EIP, VPC, AMP workspace, Firehose, S3, alarms/Lambda/SNS and workshop log groups are absent using their recorded IDs. AWS-managed EKS service-linked roles can remain and are not billed workshop workloads. Previously ingested CloudWatch metric and X-Ray trace history can remain under service-managed retention after collectors are removed; empty Terraform state does not erase every historical observation. Retain state/output IDs until verification completes, then remove local credentials/kubeconfig/rendered artifacts according to your retention decision.
