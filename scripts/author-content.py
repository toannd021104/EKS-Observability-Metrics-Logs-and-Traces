#!/usr/bin/env python3
"""Canonical workshop prose. Regenerate pages after editing this authoring source."""
from pathlib import Path
import textwrap, shutil, json
ROOT=Path(__file__).resolve().parents[1]
C=ROOT/'workshop/content'
# Scaffold-only pages are removed once; the generator owns learner Markdown, not evidence images.
P={}
def page(path,title,weight,body):P[path]=(title,weight,textwrap.dedent(body).strip())
page('','Amazon EKS Logging, Monitoring & Observability',0,r'''
## An Orders failure should leave an explainable trail

A customer reports that placing an order sometimes fails. The Kubernetes Deployment is available, CPU looks normal, and a successful `/healthz` response tells you little about the inventory call. You need to locate the failed hop, distinguish an application defect from a scheduling or capacity problem, and show why your diagnosis fits the evidence.

This workshop follows one **Orders API → inventory** business request. The same services produce structured stdout logs, bounded-label Prometheus metrics and OpenTelemetry spans. You build the collection paths, query their outputs, introduce controlled failures and defend a centralized architecture.

![Telemetry ownership and destinations](overview.svg "The three signal paths have explicit owners. The metric collector changes between modes; Fluent Bit and trace-only ADOT remain separate.")

## What you will demonstrate

- Trace each signal from its original producer through enrichment, buffering, storage and query to an operational decision.
- Export all five EKS control-plane log types; distinguish managed delivery from node-level collection.
- Collect CRI application logs and selected AL2023 journal records using one Fluent Bit DaemonSet.
- Distinguish the HPA resource API from monitoring; compare Container Insights, local Prometheus/Grafana and AMP without installing competing infrastructure scrapers.
- Diagnose an intentional downstream error using its log, metric and trace; distinguish CrashLoopBackOff, OOMKilled and node readiness symptoms.
- Build a log-derived autoscaler error metric, alarm, EventBridge rule and record-only Lambda.
- Separate OAM access sharing from organization log replication and an S3 archival storage path.

The audience is engineers and Solution Architects comfortable with shell commands, IAM, Kubernetes objects and basic Terraform. Foundational explanations lead into **Level 300 implementation and diagnosis**. This is an original lab based on official documentation, not an AWS-endorsed workshop.

## Choose a route and budget

| Route | Modules | Planning estimate |
| --- | --- | --- |
| Foundation and AWS-native operations | Preparation, architecture, logging, CloudWatch metrics, queries, alerts, traces | 6–8 hours including waits |
| Full implementation and design review | Add Prometheus/Grafana, AMP, faults, archive and centralized architecture | 10–14 hours across two sessions |
| Multi-account extension | OAM and organization centralization with eligible accounts | Additional setup and approval time; not available in every sandbox |

These are author estimates, not measured learner completion times. The sidebar orders the full route. The source download contains Terraform, Helm values, Kubernetes YAML, Python and CLI helpers. All instructions start from the repository root unless another directory is named.

The reference target is **Linux AL2023 EC2 workers, EKS 1.35, us-east-1**. Fargate, Windows, EKS Auto Mode and production HA require adaptations. The metrics-mode handoff deliberately leaves a collection gap rather than silently running two infrastructure collectors.

> Billable components include EKS, two EC2 workers, EBS, NAT, public IPv4, CloudWatch ingestion/query/storage, X-Ray, optional AMP, Firehose, S3 and Athena. Follow [cleanup](9-operations/4-cleanup/_index.md); a stopped browser does not stop charges.

Start with [architecture](1-architecture/_index.md), then [preparation](2-preparation/_index.md). The [verification record](9-operations/5-verification/_index.md) distinguishes expected outcomes from observations and identifies unexecuted extensions.
''')
page('1-architecture','1. Explain the telemetry architecture',10,r'''
## Problem: one symptom can have several causes

An HTTP 500 can follow an inventory exception, failed DNS, a timeout, a denied connection or no ready backend. A restart may be an intentional process exit, an OOM kill or a liveness failure. Collecting more data is useful only if it lets you test competing explanations.

**Logs** record discrete events and their context. **Metrics** aggregate measurements over time under a bounded label/dimension set. **Traces** connect timed spans of a sampled operation across process boundaries. A Kubernetes Event is an API object describing an observed state transition; it is not automatically a durable application log.

| Signal | Producer | Collection method | Storage/query | What it cannot establish alone |
| --- | --- | --- | --- | --- |
| Control-plane logs | Managed EKS API/audit/authenticator/controllers/scheduler | EKS service delivery | CloudWatch Logs / Logs Insights | Which application dependency returned an error |
| Application logs | Python process stdout/stderr | CRI files → Fluent Bit tail | CloudWatch application group | Reliable request latency distribution |
| Node logs | kubelet/containerd/kernel journal | Fluent Bit systemd inputs | dataplane and host groups | Every event before collection started |
| Kubernetes Events | Kubernetes components | API watch → event-watcher stdout → Fluent Bit | application group | An exactly-once historical event ledger |
| Infrastructure metrics | kubelet/cAdvisor; object-state exporters | Selected CW or Prometheus profile | CloudWatch or Prometheus/AMP | Full causal explanation of a failed request |
| Application metrics | `/metrics` in both services | Prometheus scrape in prom/AMP mode | PromQL / Grafana | Identity of every failed request |
| Spans | OpenTelemetry SDK | OTLP → ADOT → X-Ray | X-Ray trace retrieval | Unsampled requests or logs never emitted |

Read [Kubernetes logging](https://kubernetes.io/docs/concepts/cluster-administration/logging/), [resource metrics](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) and [ADOT/X-Ray](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-adot.html).

## Architecture and ownership

![The implementation paths](overview.svg "Managed AWS backends are outside the worker VPC. OTLP inside the lab is plaintext; AWS API export uses TLS and AWS credentials.")

The current [ADOT getting-started guide](https://aws-otel.github.io/docs/getting-started/collector) recommends CloudWatch Agent for exporting to AWS destinations. This workshop deliberately keeps a trace-only ADOT gateway to expose its processing stages and satisfy the ADOT exercise. A consolidated native alternative must remove that gateway/export path before enabling equivalent CloudWatch-agent OTLP ingestion; this lab is not a claim that separate ADOT is AWS's current default recommendation.

The recurring business path is `POST /orders → POST /reserve`. Each process logs its service, route, severity, trace ID and span ID. Counters group by service, route and status; trace IDs and order IDs stay out of metric labels because those dimensions grow with traffic.

Collection, processing, storage, query, visualization and alerting are separate responsibilities. Fluent Bit enriches records, buffers them and calls `PutLogEvents`; CloudWatch stores them; Logs Insights scans a selected time range; a metric filter produces a numerical time series; an alarm evaluates that series. A successful collector Pod does not prove any later stage worked.

## Prove the mental model

Before provisioning, draw the path of one error log and one slow request span. Identify the producer, transport, AWS identity, destination and expected observation at each boundary. Check your path against the table above. A path that sends managed control-plane logs through Fluent Bit is incorrect.

Continue to [collection modes](1-modes/_index.md) before installing anything.
''')
page('1-architecture/1-modes','1.1 Select collectors without duplicating ingestion',10,r'''
## Why installations must have an owner

The CloudWatch Observability add-on can install several collection features. Version 8.x also enables OTLP and ServiceMonitor/PodMonitor scraping by default. Installing its defaults alongside kube-prometheus-stack and an ADOT receiver can duplicate metrics, traces or listeners. See the [current AWS defaults](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/install-CloudWatch-Observability-EKS-addon.html).

This workshop uses a deliberate split:

| Capability | CloudWatch mode | Prometheus mode | AMP mode |
| --- | --- | --- | --- |
| Container/node logs | Standalone Fluent Bit | Same DaemonSet | Same DaemonSet |
| Infrastructure metrics | CloudWatch Agent / classic enhanced Container Insights | kube-prometheus-stack | The same Prometheus scraper with remote_write |
| Application `/metrics` | Not collected in this profile | Prometheus | Same scrape, sent to AMP |
| Traces | ADOT trace-only Deployment | Same | Same |
| HPA CPU/memory | Metrics Server, separate optional dependency | Same | Same |
| Kubernetes object state | Add-on-owned needs reviewed; this profile disables its KSM | Chart-owned kube-state-metrics | Same chart-owned exporter |

AMP mode keeps **two hours of local Prometheus data** and exports to AMP. This duplicates storage intentionally; it does not add a second scraper. Local Grafana continues to query local Prometheus unless you separately configure an AMP data source and query identity. An AMP query lesson proves remote storage independently.

`labs/cloudwatch-config.json` explicitly disables add-on Fluent Bit, Application Signals, OTLP, Prometheus monitor scraping, OTel Container Insights, KSM and GPU exporters. Standalone Fluent Bit remains active when the metric add-on is removed. This is a teaching choice; a production design may consolidate collectors after reviewing every pipeline.

## Inspect the state transition

```bash
source scripts/env.sh
kubectl get daemonsets,deployments -A
helm list -A
aws eks list-addons --cluster-name "$CLUSTER_NAME"
```

Expected: you can identify one owner for each signal, not merely count Pods. After the native lesson, `scripts/metrics-mode.py prometheus` removes the CW add-on and waits before introducing Prometheus. The reverse switch uninstalls the Prometheus release first. Logs and traces are independently owned.

For a transfer exercise, propose an ADOT Prometheus-receiver design. Name the existing scrape jobs you would remove and how you would preserve Kubernetes discovery, relabeling and authentication. Adding that receiver to this lab without removing equivalent jobs is not an accepted solution.
''')
page('2-preparation','2. Establish the environment',20,r'''
## Entry conditions and boundaries

Use a disposable AWS sandbox. The supplied `guru` profile refers to the author's Pluralsight environment; verify your current identity rather than assuming it is a permanent account. Organization administration and multiple accounts are not implied by sandbox access. The reference sandbox denies OAM/Organizations reads, `t3.large` launches, AMP tagging and Lambda reserved-concurrency configuration. Use `t3.medium`; if AMP creation is allowed but tagging is denied, explicitly set `tag_amp=false` and retain the workspace alias/state for ownership. This does not grant a denied API or change the organization policy. The lab handler has no reserved concurrency setting in that environment.

Use Terraform 1.13.x or another compatible 1.x release, Helm 3.20.x, Python 3.10+, Docker capable of building Linux amd64, AWS CLI v2 and a kubectl client within the supported server version skew. The authored cluster version is 1.35; the author's globally installed 1.37 client is **not** the prescribed 1.35 client. Install the matching client under `.local/bin` using `scripts/install-tools.py`.

```bash
python3 scripts/install-tools.py
python3 -m venv .local/venv
.local/venv/bin/pip install -r requirements-dev.txt
source scripts/env.sh
aws sts get-caller-identity
.local/venv/bin/python scripts/preflight.py
```

The installer verifies downloaded tool checksums. The preflight is read-only: it checks AWS identity, resolves a compatible CloudWatch 8.x add-on and validates configuration against the service-provided schema. If no compatible 8.x version is available, stop and revise the configuration; an older add-on may reject new fields. The exact chosen add-on version is recorded in `.local/cw-addon-version.txt`.

## Permissions and network needs

The provisioning identity needs scoped authority to create the named VPC/EKS/node groups, IAM roles and OIDC provider, CloudWatch log groups/KMS key, ECR and optional AMP workspace. Later modules need alarm/Lambda/EventBridge, Firehose/S3/Glue/Athena or OAM permissions. A sandbox denial is an execution constraint, not evidence that the architecture is unsupported.

The nodes use private subnets and one NAT gateway. Outbound HTTPS reaches image registries, STS, CloudWatch Logs/Monitoring, X-Ray, AMP and optional SSM. DNS must work. The public Kubernetes endpoint is restricted to your current `/32`; private access is enabled for nodes. The single NAT is a cost/availability simplification, not HA networking.

IRSA trust is bound to each exact namespace/service-account pair. The node role does not receive collector policies. The lab keeps the CNI policy on the node role as a documented bootstrap simplification; moving it to a dedicated identity is a production improvement. IMDSv2 with hop limit 1 reduces ordinary Pod access; host-network agents still require careful review. See [IRSA limitations](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html).

All Terraform state, plans, kubeconfig, rendered account-specific YAML and ECR login data belong in ignored `.local/` or Terraform working directories. Do not publish those files or unrestricted trace/audit exports.

Continue with [foundation](1-foundation/_index.md), then [the business baseline](2-baseline/_index.md).
''')
page('2-preparation/1-foundation','2.1 Provision a bounded EKS foundation',10,r'''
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
''')
page('2-preparation/2-baseline','2.2 Establish the two-hop business baseline',20,r'''
## A health endpoint is an insufficient business check

`/healthz` proves that a Python process can answer. `POST /orders` must also call inventory and receive a successful reservation. We use the latter before and after telemetry changes.

The image contains both services; `SERVICE_NAME` selects the role. No database or persistent inventory is implemented: this is a request-flow demonstration, not a durable order system. Build once, push to the workshop ECR repository, then deploy by immutable digest:

```bash
source scripts/env.sh
bash scripts/build-app.sh
kubectl apply -f .local/rendered/adot.yaml
kubectl rollout status deployment/adot -n observability --timeout=180s
kubectl apply -f .local/rendered/workload.yaml
kubectl rollout status deployment/inventory -n orders --timeout=180s
kubectl rollout status deployment/orders-api -n orders --timeout=180s
kubectl port-forward --address 127.0.0.1 -n orders svc/orders-api 8080:8080
```

Keep that port-forward in one terminal. In a second terminal at the repository root:

```bash
curl -fsS -X POST http://127.0.0.1:8080/orders
curl -fsS http://127.0.0.1:8080/metrics | head
```

Expected business response: a generated `order_id`, `inventory.reserved=true`, and one shared 32-character trace ID in the API and inventory response. IDs are dynamic; do not compare them with a screenshot. `/metrics` exposes request counts and duration buckets after traffic. It is a monitoring endpoint, not a durable transaction record.

If Docker is unavailable, use the isolated AWS CodeBuild alternative: export `TF_VAR_repository_url` from the foundation output, `TF_VAR_cluster_name` and `TF_VAR_region`; initialize/plan/apply `labs/build`, save its outputs as `.local/build-outputs.json`, then run `.local/venv/bin/python scripts/build-app-codebuild.py`. The helper uploads only the four application build files to the private source bucket, starts a bounded build, waits for success and records the ECR digest. This is an alternative to the local Docker build, not a second image requirement. CodeBuild uses privileged Docker inside its managed build environment and adds build/S3/log costs. Its role is limited to the source bucket, target repository and build log group. Destroy that optional module and its source object during cleanup.

The app runs unprivileged without an AWS role or service-account token. The trace collector alone uses its dedicated export role. OTLP gRPC is plaintext inside the cluster in this lab; a production design needs an explicit TLS/authentication and network-policy decision.

If image pull fails, inspect `kubectl describe pod` for the exact ECR/DNS/authentication error. If the business response fails while health succeeds, inspect the API log and inventory Service/endpoints before assuming an AWS permission issue. Return to this same POST after each fault and configuration change.
''')
page('3-logging','3. Collect logs at the correct layer',30,r'''
## Problem → mechanism → evidence

`kubectl logs` is valuable while a container and its rotated files still exist. It is not a centralized retention strategy. Node logs and control-plane logs also originate outside the application process, so a single tail command cannot cover all layers.

![Distinct logging producers](logging.svg "Managed control-plane delivery goes straight to CloudWatch. Fluent Bit reads worker-node files and journals; it cannot read managed control-plane host files.")

Follow these lessons in order:

1. [Control-plane delivery](1-control-plane/_index.md): choose all five log types and inspect their streams.
2. [Node and container collection](2-fluent-bit/_index.md): deploy one Fluent Bit DaemonSet, enrich records and inspect buffering.
3. [Events and autoscaler](3-events-autoscaler/_index.md): preserve new Events and collect the real autoscaler stdout.

A CloudWatch **log group** sets retention, encryption and access boundaries. A **log stream** groups events from a producer; it is not an IAM role. A **log event** has a timestamp and message. In this lab the application, host, dataplane and performance groups are separate; enabling retention on one does not configure the others.

CloudWatch encrypts logs at rest by default. A customer-managed KMS key adds a key-policy/dependency boundary; it does not redact credentials emitted by the application. The Terraform key permits the regional Logs service for the workshop encryption contexts. See [KMS encryption](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html).

Verification requires an actual record with the expected producer fields in the expected group, not simply a Running Fluent Bit Pod. Keep the source request and collection time window so an old record cannot be mistaken for new delivery.
''')
page('3-logging/1-control-plane','3.1 Enable and interpret control-plane logs',10,r'''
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
''')
page('3-logging/2-fluent-bit','3.2 Build a single enriched, buffered Fluent Bit pipeline',20,r'''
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
''')
page('3-logging/3-events-autoscaler','3.3 Preserve Events and observe the real autoscaler',30,r'''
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
''')
page('4-metrics','4. Understand and collect metrics',40,r'''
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
''')
page('4-metrics/1-cloudwatch','4.1 Collect native metrics with Container Insights',10,r'''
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
''')
page('4-metrics/2-prometheus','4.2 Switch to one Prometheus scraper and Grafana',20,r'''
## Why a different backend changes the operating model

Prometheus pulls numeric samples from discovered targets and stores time series. kube-prometheus-stack supplies an operator, Prometheus, Alertmanager, kube-state-metrics, Node Exporter and Grafana. It is not merely a Grafana skin over CloudWatch. In EKS, managed scheduler/controller-manager/etcd metrics endpoints are not exposed like self-managed control-plane hosts; the supplied values disable those targets.

```bash
source scripts/env.sh
.local/venv/bin/python scripts/metrics-mode.py prometheus
kubectl get pods -n observability
kubectl get servicemonitors -A
kubectl get prometheus -n observability -o yaml
kubectl port-forward --address 127.0.0.1 -n observability svc/obs-prometheus 9090:9090
```

The handoff removes the CW metric add-on first and preserves Fluent Bit. In Prometheus **Status → Targets**, inspect node, kubelet/cAdvisor, KSM and both application targets. A configured target is not necessarily UP. ServiceMonitors must match both the Prometheus selector and the Service labels/port name. This chart uses `release=obs`; the application monitor carries that label too.

After generating business traffic, run:

```promql
sum by (service, status) (rate(orders_http_requests_total[2m]))
```

The result needs two or more recent scrapes; no series may mean no matching target, no requests or too little range. `sum by(service)` prevents Pod replicas from appearing as separate business totals. Never add trace IDs as metric labels.

In another terminal, expose Grafana locally:

```bash
kubectl port-forward --address 127.0.0.1 -n observability svc/obs-grafana 3000:80
```

Retrieve the **generated** admin password from the `obs-grafana` Secret locally; do not paste it into reports or screenshots. The default username is admin. Import `labs/queries/grafana-orders.json` through **Dashboards → New → Import**, choose the local Prometheus data source if requested, then inspect request rate/error ratio/p95 duration. This dashboard's p95 uses histogram buckets and is an estimate.

Prometheus/Grafana/Alertmanager storage is ephemeral in this lab, with a two-hour retention limit. A Pod replacement can lose local history. Production needs storage, HA, backup, query controls and upgrade ownership. Source: [Prometheus overview](https://prometheus.io/docs/introduction/overview/).
''')
page('4-metrics/3-amp','4.3 Remote-write to Amazon Managed Service for Prometheus',30,r'''
## A managed store does not automatically discover targets

AMP accepts Prometheus remote_write samples. The cluster still needs a scraper, target permissions, relabeling and an AWS identity. This profile reuses the existing Prometheus instance rather than adding an ADOT Prometheus receiver or a second agent.

Enable `enable_amp=true` in the foundation tfvars, review/apply the update, and refresh outputs:

```bash
terraform -chdir=labs/foundation plan -var-file=../../.local/foundation.tfvars.json -out=../../.local/amp.tfplan
terraform -chdir=labs/foundation apply ../../.local/amp.tfplan
terraform -chdir=labs/foundation output -json > .local/outputs.json
python3 scripts/render.py
.local/venv/bin/python scripts/metrics-mode.py amp
```

The rendered values annotate the exact `observability/prometheus` service account with its IRSA role and add `remoteWrite.url=<workspace>/api/v1/remote_write`, SigV4 Region and a bounded queue. Export permission is scoped to the workshop workspace. The role also has read permissions for an explicit query exercise; separate writer and reader roles in a production design.

Inspect Prometheus's remote-write metrics and collector logs. A remote-write configuration alone does not prove ingestion. Use **AMP → workspace → query** if available, or the supplied SigV4 CLI query helper:

```bash
.local/venv/bin/python scripts/query-amp.py 'sum(orders_http_requests_total)'
```

Expected: a successful AMP API response containing a current series from the workshop cluster after traffic. The helper assumes the workshop Prometheus role using a short-lived Kubernetes TokenRequest; the operator needs permission to create that token. It does not grant the global provisioning identity arbitrary AMP query access.

The two-hour local TSDB remains by design. Local Grafana is not automatically querying AMP. To demonstrate managed querying, preserve the AMP response and timestamp as separate evidence. See [AWS remote_write setup](https://docs.aws.amazon.com/prometheus/latest/userguide/AMP-onboard-ingest-metrics-existing-Prometheus.html). Watch cardinality, scrape frequency and remote queue failures; a long-lived backlog can create data loss when bounded resources are exhausted.
''')
page('4-metrics/4-resource-api','4.4 Distinguish autoscaling resource metrics from monitoring',40,r'''
## Why a working Grafana panel does not fix HPA

Metrics Server pulls recent kubelet CPU/memory resource measurements over authenticated HTTPS and exposes the aggregated `metrics.k8s.io` API. HPA reads that API in its control loop; this is neither a Prometheus query nor a long-term metrics store. HPA and `kubectl top` consume that API. Prometheus stores monitoring samples behind its own query API; installing it does not automatically provide the HPA resource API. A Prometheus adapter/custom metric design is another architecture, not part of this lab's default HPA path.

```bash
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top pods -n orders
kubectl get --raw /apis/metrics.k8s.io/v1beta1/namespaces/orders/pods
```

If the APIService is absent, that is an expected missing dependency on a new cluster. Resolve the compatible EKS Metrics Server add-on with `describe-addon-versions`, inspect its schema and install it once. Do not simultaneously install the add-on and a Helm copy. The workshop's `scripts/install-metrics-server.py` records the chosen version and waits for ACTIVE.

```bash
.local/venv/bin/python scripts/install-metrics-server.py
kubectl top pods -n orders
kubectl apply -f labs/app/hpa.yaml
kubectl describe hpa orders-api -n orders
```

Expected: numeric samples, a known CPU target and scaling bounded to 2–3 replicas. The Deployment sets CPU requests; HPA utilization is usage relative to requests. `<unknown>` is a collection/API/request-definition problem to diagnose, not proof of low load. The app does not generate sustained CPU work from ordinary low-rate requests, so do not claim that installing this HPA proves an actual scale-out.

The [Kubernetes resource metrics pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) describes why this short-lived data feed is different from historical monitoring. For a transfer task, explain what must change if scaling on orders-per-second rather than CPU. Delete the optional HPA before fault experiments to keep replica behavior predictable.
''')
page('5-query','5. Query evidence and visualize the right signal',50,r'''
## Choose a query engine by what is stored

Logs Insights searches log records. Metrics Insights selects/aggregates CloudWatch time series. Metric Math combines series. PromQL evaluates Prometheus/AMP samples. Athena queries decoded objects in S3. A dashboard is a visualization surface, not another collector or a proof that data is correct.

| Capability | Input → output | Appropriate use | Common mistake |
| --- | --- | --- | --- |
| Logs Insights | Log records → query rows/aggregates | Recent error context, Pod/trace lookup | Scanning every group for every refresh |
| Metric Filter | New matching logs → numeric metric | Count known autoscaler error shapes | Expecting historical backfill or zero with no ingestion |
| Subscription Filter | New matching log batches → stream destination | Delivery/archival/processing | Treating it as a numerical alarm |
| Contributor Insights | Matching records → ranked contributors | Top noisy services or bounded identities | Equating a contributor rank with a cause |
| Metrics Insights | CloudWatch series → SQL-like aggregate | Dynamic fleet/cluster queries | Using Logs Insights syntax |
| Metric Math | Numeric series → derived numeric series | Error ratios and per-capacity values | Dividing incompatible dimensions or hiding missing data |
| PromQL | Sampled series → vectors/scalars | Rates, histograms, object-state rules | Summing counters before handling resets |
| Athena | S3 table rows → SQL results | Historical/cross-dataset investigations | Querying raw compressed subscription envelopes as app JSON |

Proceed to [live queries](1-live-queries/_index.md) and [archive/Athena](2-archive/_index.md). At every step, bound the time window, name the group/namespace/workspace and record what no result would mean.
''')
page('5-query/1-live-queries','5.1 Query recent logs, metrics and contributors',10,r'''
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
''')
page('5-query/2-archive','5.2 Archive through Firehose and query decoded records with Athena',20,r'''
## Storage centralization is a data-format problem too

The subscription receives CloudWatch **delivery envelopes**, compressed with gzip. It does not receive a clean table of application JSON objects. This lab preserves the bytes in S3 through Firehose, then explicitly decodes selected objects into newline-delimited rows for Athena. Managed Firehose decompression/message extraction is another option; it requires reviewed processing configuration and schema handling.

![Archive and decode before querying](archive.svg "The decoder is a learner-run script, not a hidden Lambda. The raw and curated prefixes hold different formats.")

```bash
source scripts/env.sh
export TF_VAR_region="$AWS_REGION" TF_VAR_cluster_name="$CLUSTER_NAME"
terraform -chdir=labs/archive init
terraform -chdir=labs/archive plan -out=../../.local/archive.tfplan
terraform -chdir=labs/archive apply ../../.local/archive.tfplan
terraform -chdir=labs/archive output -json > .local/archive-outputs.json
```

The module creates a private SSE-S3 bucket, Firehose delivery stream, subscription on the application group, a Glue table and an Athena workgroup with a 100 MB per-query cutoff. Existing logs are not replayed. Generate new business traffic, wait beyond the configured buffering interval and list `raw/` in the bucket from the output. A configured subscription without delivered objects is not verification.

Download **one actual object** to `.local/raw.gz`, then:

```bash
.local/venv/bin/python scripts/curate-archive.py .local/raw.gz .local/curated.ndjson
```

The decoder handles concatenated gzip members and CloudWatch DATA_MESSAGE envelopes, skipping control messages. Upload the NDJSON under `curated/` in the same bucket. Each row preserves `event_id`, timestamp, source account, group, stream and message. Retries may produce duplicates; use event IDs when deriving counts.

In Athena, choose the module's workgroup/database and run:

```sql
SELECT source_account, json_extract_scalar(message, '$.data.service') AS service,
       count(DISTINCT event_id) AS distinct_events
FROM logs
WHERE json_extract_scalar(message, '$.data.severity') = 'ERROR'
GROUP BY 1, 2;
```

Expected: rows only after new error records were delivered, decoded and uploaded. This is an archived event count, not a real-time alert. JSON SerDe requires the format documented in [Athena JSON guidance](https://docs.aws.amazon.com/athena/latest/ug/json-serde.html). Bound bytes, use curated partitions/columnar formats for larger deployments, and avoid leaving duplicate raw and curated copies indefinitely. [CloudWatch subscription delivery](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html) explains its separate retry/delivery semantics.
''')
page('6-alerting','6. Turn observations into useful actions',60,r'''
## Decide what an alert should cause someone to do

A static threshold is appropriate for a clearly forbidden or actionable event. Anomaly detection estimates expected behavior from historical data; a new sparse metric may not yet support a useful model. A composite alarm combines alarm states; it does not merge raw samples or magically diagnose causality.

![Two alarm delivery branches](alerts.svg "SNS is an alarm action. EventBridge separately receives alarm-state events and invokes the record-only Lambda; SNS is not an automatic intermediate hop to EventBridge.")

The [autoscaler lesson](1-autoscaler/_index.md) builds a log-derived metric and tests true/false cases. The [fault lesson](2-faults/_index.md) connects Kubernetes state metrics and logs to CrashLoopBackOff, OOM and node readiness. The [automation lesson](3-automation/_index.md) deliberately records events rather than rebooting nodes or scaling on an unproven diagnosis.

Prometheus rules run in the Prometheus profile and send firing/resolved alerts to Alertmanager. Alertmanager groups, routes, inhibits and deduplicates notifications; it does not scrape nodes. The local receiver in this lab retains observable alert state without sending email/Slack. Helm merges configuration maps. Replacing receivers while retaining an inherited child route can leave an undefined receiver and prevent Alertmanager reconciliation. The supplied `route.routes=[]` intentionally clears default child routes; verify the Alertmanager status conditions and received alerts, not only a successful Helm exit. Production receiver routing, credentials, silences and escalation ownership need a separate design. See [Prometheus alerting](https://prometheus.io/docs/alerting/latest/overview/).

Thresholds and `for` durations in the lab are proposed teaching values, not validated production SLOs. A finite fault set cannot establish that every real incident will be detected.
''')
page('6-alerting/1-autoscaler','6.1 Count autoscaler errors and prove the alarm path',10,r'''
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
''')
page('6-alerting/2-faults','6.2 Diagnose application, Pod and node failures',20,r'''
## Compare competing explanations

Start with a successful two-hop POST and enable Prometheus/AMP mode for the supplied Kubernetes-state rules. Keep the event watcher and Fluent Bit running. Generate one application failure with `POST /orders?fail=1`; this produces HTTP 500 while both Deployments can remain Ready. That is different from container unavailability.

```bash
source scripts/env.sh
kubectl apply -f .local/rendered/faults.yaml
kubectl get pods -n obs-faults -w
```

The quota limits the separate fault namespace. `crash` exits with code 7; `oom` allocates more than its 48 MiB limit. Wait for actual state transitions before querying:

```bash
kubectl logs crash -n obs-faults --previous
kubectl get pod oom -n obs-faults -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
kubectl describe pod oom -n obs-faults
```

Expected: repeated process exit/backoff for `crash`; `OOMKilled` plus restart for `oom`. A Pod can still show phase `Running` while a container is terminated or repeatedly restarting; inspect container state and readiness. Exit 137 alone is not conclusive evidence of memory pressure. Compare the termination reason, configured limit and container/node observations. Backoff is a restart delay, not the original cause.

| Symptom | First evidence | Competing explanation to test |
| --- | --- | --- |
| HTTP 500, Pods Ready | Same trace ID in API/inventory logs and spans | Dependency failure rather than failed scheduling |
| CrashLoopBackOff | Previous log and termination code | Process exit vs liveness failure vs OOM |
| OOMKilled | Last termination reason, restart increase, memory limit | Container limit vs node-level pressure |
| Pod Pending | Events, requests, taints and placement | Insufficient capacity vs unsatisfiable constraints |
| Node NotReady/Unknown | Node conditions, kubelet heartbeat/journal, SSM reachability | Heartbeat loss vs actual host loss |
| CPU/memory saturation | Usage divided by explicitly chosen limit/capacity | High requests/reservations are not actual usage |

The CrashLoop waiting-reason rule depends on a sampled state; brief transitions or interrupted kubelet reporting can prevent a long `for` window from holding. A separate `WorkshopRepeatedRestarts` rule checks restart increases and requires inspection of the termination cause. It detects repeated restarts, not proof that the reason field was always CrashLoopBackOff. The supplied Prometheus rules also include CPU/memory saturation but do not automatically create sustained load. Explain each rule's labels, denominator, missing series and evaluation window before treating a firing alarm as an incident.

## Optional node readiness fault

This requires foundation `enable_ssm_node_lab=true`, an online SSM agent, at least two Ready workshop nodes and no unrelated workloads on the selected node. Select a real node name from `kubectl get nodes`:

```bash
.local/venv/bin/python scripts/node-fault.py --node YOUR_WORKSHOP_NODE
.local/venv/bin/python scripts/node-fault.py --node YOUR_WORKSHOP_NODE --execute
kubectl get nodes -w
```

The first command is a dry-run. The second uses SSM to schedule a systemd kubelet restart after 180 seconds **before** stopping kubelet. It stops no EC2 instance and performs no drain. Existing containers can continue while heartbeat reporting stops; Ready may become Unknown only after the node-monitor grace interval. Observe the transition, the rule window and eventual recovery. If SSM is offline, stop this exercise. If automatic recovery fails, use SSM `systemctl start kubelet`; do not terminate the instance as the first diagnostic action.

Delete the fault namespace and repeat the successful business POST. Recovery requires restored node Ready and application functionality; an alarm resolving alone is insufficient.
''')
page('6-alerting/3-automation','6.3 Review anomaly detection, composites and automation',30,r'''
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
''')
page('7-tracing','7. Trace the business request across services',70,r'''
## Why logging two exceptions does not show the call structure

A trace groups spans under a common trace ID and records parent/child relationships and timing. The supplied API creates a server span, a client span for the inventory request and a propagated W3C `traceparent`; inventory extracts it and creates its own server span. The AWS X-Ray-compatible ID generator supplies trace IDs accepted by the selected export path.

![Manual instrumentation and trace-only collector](tracing.svg "Both services export spans to the same trace-only ADOT Deployment; the API-to-inventory HTTP call carries W3C context separately.")

`labs/adot/collector.yaml` uses an OTLP gRPC receiver, memory limiter, batch processor and `awsxray` exporter. It has **no metrics or logs pipeline**. Its AWS role has X-Ray write operations, not CloudWatch logs/AMP rights. The app logs correlation fields to stdout, and Fluent Bit handles them independently.

```bash
source scripts/env.sh
kubectl rollout status deployment/adot -n observability --timeout=180s
curl -sS -X POST 'http://127.0.0.1:8080/orders?fail=1'
kubectl logs deployment/adot -n observability --tail=40
```

Copy the response's `trace_id`. In **CloudWatch/X-Ray → Traces**, select the current Region/time range and find the corresponding request. `scripts/query-trace.py TRACE_ID` converts the W3C hexadecimal form to X-Ray's `1-<8>-<24>` format and retrieves segments. A screenshot with an old trace is not proof that your current export works.

```bash
.local/venv/bin/python scripts/query-trace.py YOUR_32_HEX_TRACE_ID
```

Expected: the trace includes both service names, the client/server relationship and the injected inventory error. Batch flush, ingestion and sampling introduce delay. The SDK uses parent-based sampling at ratio 1 for this small lab; production should choose a deliberate rate or sampling strategy. A trace missing one service can result from missing propagation, sampling, export errors or a request that never reached that process. Test these hypotheses separately.

## Correlate without claiming an automatic join

Filter `data.trace_id` in Logs Insights to find both service records; inspect the error-rate change in Prometheus over the same interval; then inspect span timing. A trace ID is the precise log/trace key. The metric series uses bounded service/route/status labels and a time window, so the metric correlation is contextual—not a unique per-request join. No custom Grafana exemplar or one-click CloudWatch trace link is implemented. The trace collector also has no Kubernetes-attributes processor: Hosted in fields and automatic Console log links can be empty. Adding Pod/node context needs explicit resource attributes or a configured enrichment processor with reviewed RBAC; deploying a collector on EKS does not add that context by itself.

For latency analysis, call `/orders?downstream_delay=1` and compare the client and inventory spans against the successful baseline. The aggregate p95 is not the latency of that exact request. Read [OpenTelemetry Python instrumentation](https://opentelemetry.io/docs/languages/python/instrumentation/) and [ADOT/X-Ray integration](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-adot.html). This workshop uses OTel/ADOT rather than introducing a new dependency on the legacy X-Ray SDK/daemon.
''')
page('8-centralization','8. Design centralized access and storage deliberately',80,r'''
## A single screen and a single copy are different outcomes

Multiple clusters in one account can use distinct cluster-prefixed groups and labels, then share dashboards/queries. Multiple accounts introduce IAM trust; multiple Regions add data-residency, access and transport decisions. Do not solve all three simply by deleting the cluster label.

| Approach | Data location | Access boundary | Regional / organizational constraint |
| --- | --- | --- | --- |
| CloudWatch OAM | Remains in source accounts | Regional sink policy + source link + user permissions | Same-Region links; configure separately per Region |
| CloudWatch Logs Centralization | Replicated into destination account/Region | Organization centralization configuration and encryption | Requires eligible AWS Organizations setup; new incoming data only |
| Subscription → Kinesis/Firehose → storage | Delivered copies in chosen destination | Destination trust, delivery role, downstream storage policies | Service/destination regional rules; not arbitrary cross-Region ARN substitution |
| Prometheus → shared AMP workspace | Samples in workspace Region | SigV4 writer/query roles | Preserve cluster/account identity and cardinality; workspace isolation decisions |

CloudWatch has additional metric centralization and cross-Region dashboard capabilities; this workshop does not claim that OAM is the only centralized option or that its regional links replicate metrics across Regions. Check the current service/Region documentation for the selected design.

[OAM](1-oam/_index.md) supplies a runnable two-account Terraform extension. [Organization log replication](2-org-logs/_index.md) is a privileged extension. [Subscription alternatives](3-streams/_index.md) compares the implemented Firehose archive with Kinesis/OpenSearch patterns. A single-account sandbox can execute the archive, but cannot prove a two-account trust relationship or an Organizations rule.
''')
page('8-centralization/1-oam','8.1 Share regional access through OAM',10,r'''
## Problem: operators need visibility without relocating every record

![Regional OAM access sharing](access.svg "Solid arrows show ingestion into source-owned storage. Dashed OAM associations grant same-Region access; links and sinks are not telemetry forwarding hops.")

Use two eligible AWS accounts in the **same Region**. The monitoring account creates a sink and a policy limited to the selected source account IDs and allowed resource types. Each source creates a link; its users do not gain reciprocal access to the monitoring account. Query permissions for the monitoring users are an additional requirement. [AWS OAM documentation](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Unified-Cross-Account.html).

From the repository root, select an explicitly configured monitoring profile:

```bash
AWS_PROFILE=YOUR_MONITOR_PROFILE terraform -chdir=labs/oam/monitor init
AWS_PROFILE=YOUR_MONITOR_PROFILE terraform -chdir=labs/oam/monitor plan -var='source_account_ids=["YOUR_SOURCE_ACCOUNT_ID"]' -out=../../../.local/oam-monitor.tfplan
AWS_PROFILE=YOUR_MONITOR_PROFILE terraform -chdir=labs/oam/monitor apply ../../../.local/oam-monitor.tfplan
AWS_PROFILE=YOUR_MONITOR_PROFILE terraform -chdir=labs/oam/monitor output -raw sink_arn
```

Use the resulting sink ARN with the source profile:

```bash
AWS_PROFILE=YOUR_SOURCE_PROFILE terraform -chdir=labs/oam/source init
AWS_PROFILE=YOUR_SOURCE_PROFILE terraform -chdir=labs/oam/source plan -var='sink_arn=YOUR_SINK_ARN' -out=../../../.local/oam-source.tfplan
AWS_PROFILE=YOUR_SOURCE_PROFILE terraform -chdir=labs/oam/source apply ../../../.local/oam-source.tfplan
```

The module shares metrics and logs account-wide; narrow the supported link filters before using it outside the dedicated lab accounts. In the monitoring account's CloudWatch Console, select the source account/cluster and query a known recent record/metric. In the source, confirm the original group and retention still exist. Those two observations demonstrate access without claiming a copied destination log group.

A same-account link test is not equivalent to the intended cross-account exercise. If you have only `guru`, inspect and validate the modules locally and mark live execution unavailable. Tear down source links before the sink policy/sink.
''')
page('8-centralization/2-org-logs','8.2 Replicate new logs with organization centralization',20,r'''
## Why this extension needs a different authority

![Two storage-centralization choices](central-storage.svg "The top path is organization log replication; the lower path is a streaming alternative. They are choices, not a requirement to duplicate every record twice.")

CloudWatch Logs Centralization uses AWS Organizations rules to replicate matching **new** logs from selected source accounts/Regions into a destination account/Region. Existing historical data is not automatically backfilled. Rule administration belongs to the management account or a delegated administrator; source/destination membership, trusted access and KMS behavior must be reviewed. See [AWS setup and limitations](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatchLogs_Centralization.html).

Use Console **CloudWatch → Settings / centralization → Logs centralization** with the authorized organization administrator. Select source accounts/OUs and Regions, log-group criteria, destination account/Region and the encryption strategy. Review whether customer-managed-key source groups are included, how destination keys are selected and whether a backup Region is justified. Console navigation can evolve; the rule's stored configuration is the authority.

`labs/centralization/api-skeleton.json` was generated from the installed AWS CLI model. It is an **unfilled API schema example**, not a safe ready-to-run rule. To use CLI, generate a fresh skeleton, fill only fields applicable to the intended rule, review the current API and save the concrete JSON under `.local/`. Do not submit empty placeholder accounts or inherited encryption settings.

```bash
aws observabilityadmin create-centralization-rule-for-organization --generate-cli-skeleton input
```

Expected output: the locally generated request structure; no rule is created by that command. Use the official setup workflow for the privileged creation step after the concrete source/destination/encryption choices are made.

## Verify with a new marker and inspect both locations

After rule creation, generate a distinct non-sensitive business log record. Find it in the source and destination with matching content/time/source attribution; inspect rule health and CloudTrail for failures. Confirm the chosen retention/encryption in the destination rather than assuming source settings were inherited. An old source log absent from the destination may be expected historical behavior, not a replication fault.

The extension is complete only with those observations and rule cleanup. A single-account archive or a diagram alone is not evidence of organization centralization.
''')
page('8-centralization/3-streams','8.3 Compare subscriptions, streams and downstream stores',30,r'''
## The implemented branch and the alternatives

The [archive lab](../../5-query/2-archive/_index.md) implements **application group → subscription → Firehose → S3** in one account/Region. That is a real storage copy path with explicit compressed-envelope decoding. It does not silently claim organization-wide coverage.

| Alternative | Why select it | Responsibility introduced |
| --- | --- | --- |
| Kinesis Data Streams + consumers | Multiple independent consumers, replay within stream retention | Shards/capacity, consumer checkpoints, retries and downstream ownership |
| Firehose → S3 | Buffered managed delivery and low-cost archive | Latency, format, failed records, downstream table layout |
| Firehose → OpenSearch | Search/analytics on delivered documents | Transformation, indexing strategy, access, capacity and retention |
| CloudWatch cross-account destination | Controlled source-to-destination trust | Destination resource policy, sender role, regional constraints |

A subscription filter selects new records and sends batches. A metric filter emits numbers; it cannot replace delivery. Review subscription quotas on each group before adding another route. Cross-account subscriptions use a destination and policies; cross-Region delivery depends on the service-supported pattern, not on inserting a remote ARN into the same-account example. See [CloudWatch subscription patterns](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html).

Avoid recursion: exclude the delivery pipeline's own logs and Lambda handler groups when broadening account-wide subscriptions. Use output error metrics, failed-record storage and bounded retries to detect loss. Preserve source account/Region/cluster fields when multiple sources converge, and treat duplicates as a normal delivery consideration rather than assuming exactly-once behavior.

**Architecture challenge:** a customer needs regional data residency, a global operator view and a 90-day forensic archive. Propose which data stays regional, which access is shared and which records are copied. Name the keys, roles, query path, cost drivers and evidence required to verify the design. A correct answer can use different solutions, but must not equate centralized access with relocated storage.
''')
page('9-operations','9. Operate and defend the design',90,r'''
## Close the customer and technical story

The evidence should now connect a business symptom to an identifiable producer, a working collection/export path and a justified diagnostic conclusion. The remaining work is to protect the telemetry system, control its cost, document limits and remove billable resources.

Continue through [security/networking](1-security/_index.md), [troubleshooting](2-troubleshooting/_index.md), [cost](3-cost/_index.md), [cleanup](4-cleanup/_index.md) and [verification](5-verification/_index.md).

For a Presales/SA review, ask who owns cross-account access, who can read audit/trace payloads, how long each data class must remain, what ingestion loss is acceptable, which regions may store it, and which team maintains collectors. Compare a native managed route, an operated Prometheus route and a managed Prometheus backend under the same workload and retention goals. A larger product list does not establish stronger observability.

A useful demonstration sequence is: successful two-hop order → injected dependency failure → matching trace/log evidence → aggregate error metric → alarm/action evidence → recovery → centralization boundary explanation → cleanup proof. Preserve timestamps and distinguish live screenshots from architectural illustrations.
''')
page('9-operations/1-security','9.1 Review security, IAM and networking',10,r'''
## Telemetry is sensitive operational data

Audit records, exception text, Pod metadata and trace attributes can contain identity, topology and application information. The supplied app logs generated IDs and no credentials/customer payload. That is a deliberate minimization choice, not a universal property of tracing. Redact at the producer where possible; masking a dashboard does not erase the stored record.

| Identity | Required responsibility | Deliberately absent |
| --- | --- | --- |
| Orders/inventory | No AWS export role; app service account token disabled | Direct CloudWatch/X-Ray/AMP write |
| Fluent Bit | Write named application/host/dataplane streams | Arbitrary group creation or infrastructure mutation |
| CW add-on agent | AWS-managed agent export policy for the native lab | Permissions on the application role |
| ADOT | X-Ray write operations | AMP/log export rights in the supplied pipeline |
| Prometheus | Optional workspace-scoped remote_write/query | General CloudWatch/EC2 write |
| Event watcher | list/watch Events | List Secrets or mutate Pods |
| Autoscaler | AWS discovery; tagged-ASG bounded capacity changes | Unrestricted capacity changes across accounts |
| Alarm Lambda | Write its own log records | Node restart or cluster mutations |

The managed CloudWatchAgentServerPolicy is broader than the custom Fluent Bit role; reduce it against the observed configuration for a production deployment. IRSA trust uses the exact subject and audience. IMDS restrictions help but do not make host-level agents an untrusted-tenant isolation boundary.

Private nodes need DNS and egress to the selected AWS APIs/image registries. The lab uses one NAT gateway instead of enumerating all VPC endpoints. A production private-only design must review Logs, Monitoring, STS, X-Ray, AMP, ECR API/DKR, S3, EKS and optional SSM endpoints and their Region-specific availability/policies. A VPC endpoint changes connectivity; it does not grant an IAM action.

No Ingress or LoadBalancer exposes Grafana/Prometheus/OTLP. Port-forwards bind only localhost. OTLP inside the cluster is plaintext; RBAC is not transport encryption. Adopt mTLS/authentication and enforced network policies where the threat model requires them, and test that the CNI actually enforces any policy before claiming isolation.

The log KMS key is workshop-owned. Removing/granting decrypt access and deleting a log group are separate operations. Deleting the key before retained logs expire can make investigations impossible. [CloudWatch KMS guidance](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html).
''')
page('9-operations/2-troubleshooting','9.2 Diagnose the pipeline before changing permissions',20,r'''
## Follow the first missing observation

| Symptom | Distinguish these causes | Diagnostic observation | Continue when |
| --- | --- | --- | --- |
| No application logs | App emitted nothing / tail path wrong / export failed | `kubectl logs`, CRI mount, Fluent Bit input/output diagnostics | A new known request appears in the right group |
| Logs without metadata | Tag mismatch / API RBAC / API connectivity | Rendered prefix, ServiceAccount and Kubernetes filter errors | Pod/container/namespace fields match the producer |
| No journal records | Wrong volatile/persistent path / unit inactive / no new messages | Node OS path and journalctl for kubelet/containerd | A new matching journal record is delivered |
| CloudWatch metrics absent | Agent config / export IAM / wrong Region / no current points | Add-on health, agent logs, current metric timestamps | Current cluster-labeled samples exist |
| ServiceMonitor but no target | Namespace/label/port selector mismatch | Prometheus CR selectors and Service labels | The expected app target is UP |
| `kubectl top` fails | Metrics API missing / kubelet access / request definitions | APIService and raw resource API | Numeric resource samples are returned |
| AMP empty | Failed scrape / failed SigV4 / wrong workspace / queue backlog | Local series, remote-write metrics and AMP query | A current remote series is returned |
| Trace missing inventory | No request hop / missing propagation / sampling / export | Business response, trace IDs in both logs, collector logs | Parent/child spans for the same request exist |
| CA alarm silent | Old event / filter mismatch / wrong shape / no ingestion | Actual record, TestMetricFilter, metric point then history | Each stage is independently observed |
| OAM no source | Wrong Region / sink policy / source link / viewer IAM | Link and sink details plus allowed source resource | A known recent source record is queryable |
| Archive empty | No new logs / subscription denied / Firehose buffer/error | Generate a marker; inspect delivery stream metrics | A newly delivered object decodes into rows |

A timeout is an observation about time, not automatically an IAM denial. An AccessDenied is stronger evidence about an identity/action but still requires the exact principal, resource and policy boundary. Never repair telemetry by adding administrator privileges to all node roles.

Record one disconfirming observation before settling on a root cause. For example, if both services log the same trace ID and inventory records an exception, a claim that DNS prevented the request from reaching inventory is inconsistent with the evidence.

Restore the successful business POST after every fix. Preserve sensitive raw diagnostics locally and publish only intentionally sanitized screenshots/evidence.
''')
page('9-operations/3-cost','9.3 Control cost without erasing useful evidence',30,r'''
## Match retention and collection to a question

CloudWatch ingestion/storage/query scans, Container Insights observations, custom metrics/alarms, X-Ray tracing, AMP samples/series, NAT/data transfer and archival copies have distinct cost drivers. No fixed dollar estimate is promised without current Region prices and measured volume. Check the [AWS pricing pages](https://aws.amazon.com/cloudwatch/pricing/) and account cost tools for the actual run.

- Keep the metric-owner matrix explicit; repeated collection is both a cost and an interpretation problem.
- Start with seven-day log retention for the disposable lab. Classify audit, operational and application data separately before choosing production retention.
- Bound metric labels. The app uses service/route/status; request/order/trace IDs belong in logs/traces rather than metric dimensions.
- Start with 30-second Prometheus scraping and a small sampling volume. Faster scrapes require a decision about diagnostic value and ingestion/storage cost.
- Use narrow log groups and time ranges in Logs Insights. Auto-refreshing broad queries repeatedly scans data.
- The lab samples all traces to make correlation repeatable at low traffic. Review head/tail sampling and retention at production request rates.
- S3 raw and curated copies plus Athena result objects all need lifecycle rules. Seven-day lab expiry is a backstop, not proof of deletion now.
- One NAT avoids a per-AZ HA design but still incurs hourly/processing charges; interface endpoints also have costs. Compare the actual traffic and availability requirements.

**Hands-on calculation:** count bytes ingested for a controlled five-minute workload, the number of active metric series and spans, and query bytes scanned. Estimate a monthly workload using stated traffic/retention assumptions. Label that projection as an estimate; do not present it as an observed bill.

An ingestion outage that reduces cost is not optimization. Keep a signal-health indicator and prove that the remaining telemetry still supports the defined diagnostic tasks.
''')
page('9-operations/4-cleanup','9.4 Remove resources and verify the boundaries',40,r'''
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
''')
page('9-operations/5-verification','9.5 Read the verification record and defend the result',50,r'''
## Expected results and observations are different records

The `evidence/` directory and root `VERIFICATION.md` record the checks performed for this build. Do not interpret an authored command, diagram or unit-test fixture as proof of a deployed AWS feature. Screenshots identify their actual source; architecture diagrams are explanations, not console evidence.

| Objective | Required evidence |
| --- | --- |
| Business continuity | Two-hop POST succeeds before changes and after recovery |
| Control-plane logging | All five types enabled, actual current streams/records inspected |
| Worker logging | A new app record with metadata and selected journal records reach their intended groups |
| Native metrics | Current Container Insights measurements for the workshop cluster |
| Prometheus/Grafana | Expected targets UP and current app/object-state series visualized |
| AMP | A current workspace query result, not just remote_write configuration |
| Fault diagnosis | Actual termination/state reasons and recovery; competing explanations considered |
| Autoscaler alert | Genuine source error, matched record, metric, state history and action |
| Trace correlation | Both services in one trace and matching log trace IDs |
| Archive | New S3 object, decoded rows and an Athena result |
| OAM / organization rule | Eligible account setup plus real source/destination evidence; otherwise disclose unexecuted |
| Cleanup | Output-ID-based absence checks and retained/scheduled items explicitly identified |

**Independent assessment:** implement a new application warning rule with a passing and a nonmatching test; predict its behavior under stopped ingestion. Diagnose an unseen injected issue without relying on the expected screenshot. Finally, explain why OAM access sharing would not satisfy a requirement to retain an independent copy in a security account.

For a customer recommendation, connect scope, evidence, cost, data boundaries and operational ownership. Passing this workshop's checks establishes the tested observations in the stated environment; it does not establish production HA, complete attack detection or legal compliance.
''')
# Screenshots and execution records are separate visual classes, explicitly captioned.
figures = {
 '3-logging': [('log-groups-live.png','Actual CloudWatch Console log groups and one-week retention; cropped to omit the account menu.')],
 '3-logging/1-control-plane': [('control-streams-live.png','Actual CloudWatch Console streams for the enabled control-plane types. Stream counts and suffixes are dynamic.')],
 '4-metrics/1-cloudwatch': [('native-cpu-live.png','Actual CloudWatch GetMetricWidgetImage output from the reference cluster, not a simulated graph; only the short reference collection interval is shown.')],
 '4-metrics/2-prometheus': [('prometheus-targets-live.png','Actual Prometheus target UI from the deployed EKS workload.'),('grafana-orders-live.png','Actual Grafana dashboard querying the deployed Prometheus. The interval includes controlled faults, not a production SLO measurement.')],
 '5-query/1-live-queries': [('log-correlation-record.png','Recorded actual Logs Insights API results rendered for readability; this is an execution record, not a Console screenshot.')],
 '5-query/2-archive': [('athena-record.png','Recorded actual Athena query result after decoding a delivered S3 object; the source account identifier is redacted.')],
 '6-alerting/1-autoscaler': [('error-metrics-live.png','Actual AWS-rendered metric widget. Counts include controlled reference-run failures and development corrections; this is not an incident-rate estimate.')],
 '6-alerting/2-faults': [('pod-fault-record.png','Actual Kubernetes termination observations, rendered as an execution record.'),('node-fault-record.png','Actual node-condition and Prometheus rule observations: heartbeat loss, pending/firing and recovery; this is not an EC2 stop.'),('prometheus-alerts-live.png','Actual Prometheus alert UI. Evaluate current state and the timestamped report rather than expecting every rule to fire simultaneously.')],
 '7-tracing': [('xray-services-live.png','Actual CloudWatch/X-Ray service summaries from the running two-service workload.'),('xray-trace-live.png','Actual X-Ray trace detail: Orders server span, inventory client subsegment and inventory server span for the same failed request.')]
}
for path, items in figures.items():
 title,w,body=P[path]
 entries=[f'![Reference execution]({file} "{caption}")' for file,caption in items if (C/path/file).exists()]
 if entries: P[path]=(title,w,body+'\n\n## Inspect the reference execution\n\n'+'\n\n'.join(entries)+'\n\nThese observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.')

# Remove original authoring seeds only, keeping generated assets intact.
for old in C.rglob('_index.md'):
 if str(old.parent.relative_to(C)) not in P:old.unlink()
for path,(title,w,body) in P.items():
 p=C/path;p.mkdir(parents=True,exist_ok=True)
 (p/'_index.md').write_text('---\ntitle: '+json.dumps(title)+'\nweight: '+str(w)+'\n---\n\n'+body+'\n')
# Place diagrams in page bundles for the same source-relative links on GitHub and Hugo.
placements={'':'overview','1-architecture':'overview','3-logging':'logging','4-metrics':'metrics','5-query/2-archive':'archive','6-alerting':'alerts','7-tracing':'tracing','8-centralization/1-oam':'access','8-centralization/2-org-logs':'central-storage'}
for path,name in placements.items():shutil.copy2(ROOT/'workshop/static/images'/(name+'.svg'),C/path/(name+'.svg'))
print('Authored',len(P),'English pages;',sum(len(x[2].split()) for x in P.values()),'words including commands/tables.')
