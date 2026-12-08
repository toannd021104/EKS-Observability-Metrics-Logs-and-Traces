---
title: "3.2 Build a single enriched, buffered Fluent Bit pipeline"
weight: 20
---

## How records leave a worker

The kubelet exposes container stdout/stderr via CRI log files under `/var/log/containers` symlinked to Pod files. Fluent Bit tails those files with a CRI multiline parser, tracks offsets in SQLite, derives Pod identity from the tag, queries the Kubernetes API for metadata, merges application JSON under `data`, then sends batches to CloudWatch Logs.

The DaemonSet also reads the **AL2023 persistent journal** at `/var/log/journal`: kubelet/containerd units go to `dataplane`; kernel transport goes to `host`. This profile does not promise every systemd unit is collected. On the first start, the journal inputs replay records still retained on that node; SQLite offsets then track progress. This is not recovery of records from deleted nodes. If another node image uses volatile journals under `/run/log/journal`, inspect the node and change the mount/input together; an empty directory can produce a healthy collector with no records.

## Install and inspect the generated configuration

```bash
source scripts/env.sh
python3 scripts/render.py
helm repo add eks https://aws.github.io/eks-charts
helm repo update eks
helm upgrade --install fluent-bit eks/aws-for-fluent-bit --version 0.2.1 --namespace amazon-cloudwatch --create-namespace -f .local/rendered/fluent-bit-values.yaml --wait --timeout 5m
kubectl get daemonsets,pods -n amazon-cloudwatch
kubectl get configmaps -n amazon-cloudwatch
kubectl logs -n amazon-cloudwatch -l app.kubernetes.io/instance=fluent-bit --tail=40
```

Expected: one collector on each eligible Linux node, metadata access and no recurring AccessDenied/output errors. Inspect the rendered ConfigMap: `kube.*` must map only to `application`, `dataplane.*` only to `dataplane`, and `host.*` only to `host`. The role can write those pre-created groups; it cannot create arbitrary groups. Fluent Bit's own namespace is excluded from container input to reduce collection recursion; use `kubectl logs` for its diagnostics.

`Merge_Log On`, `Merge_Log_Key data`, `Keep_Log Off` makes parsed JSON available as `data.severity` and `data.trace_id`. Non-JSON autoscaler output keeps its original `log` field. Parser/exclude annotations and arbitrary Kubernetes labels are disabled in this teaching pipeline so a workload cannot silently remove evidence or expand metadata cardinality through those options. This is not a guarantee against a workload deliberately refusing to emit logs.

## Buffering is a capacity decision

Offsets and chunks live in a writable hostPath, independent of the Pod lifecycle but **not** durable across node replacement. The configuration uses filesystem buffering and per-output filesystem limits of 100/50/50 MB. The tail setting `Mem_Buf_Limit=10MB` is not a strict total-RAM cap in filesystem mode: chunk controls such as `storage.max_chunks_up`, backlog memory, plugin state and metadata also matter. The Pod has a 256 MiB limit; this low-traffic run did not establish survival under a sustained export outage, so tune and load-test that budget before production. Unlimited retries do not create unlimited retention: the oldest queued data can be lost when finite limits are exceeded. Rotation can also remove source data before a paused reader catches up. See [Fluent Bit buffering](https://docs.fluentbit.io/manual/administration/buffering-and-storage) and [Kubernetes metadata](https://docs.fluentbit.io/manual/pipeline/filters/kubernetes).

For a node-journal query, select the dataplane group and inspect `@timestamp`, `HOSTNAME`, `SYSTEMD_UNIT` and `MESSAGE`; underscore stripping in this configuration changes the journal field names. The host group selects kernel transport, not every host daemon. Extend unit allowlists deliberately if the operational question needs other systemd services, and test for sensitive content and ingestion volume.

Generate another successful order, then query recent `data.service`, `data.trace_id` and `kubernetes.pod_name` in the application group. A parsed record with the correct Pod metadata proves more than a green DaemonSet. If metadata is absent, inspect RBAC, tag prefix and API connectivity; if output is absent, inspect AWS identity, group names, Region, KMS, network and retry logs separately.
