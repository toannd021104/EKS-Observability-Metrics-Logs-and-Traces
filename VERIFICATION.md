# Verification scope and results

Reference execution: 2026-12-06, authorized `guru` Pluralsight sandbox, us-east-1, dedicated EKS 1.35 / AL2023 EC2 workers. This is an original workshop, not an official AWS lab.

## Live observations

- Two workers became Ready. A CodeBuild build from the supplied app source succeeded and the workload used the private ECR image digest. The local two-process test also passed success, propagated trace context, injected failure and recovery.
- All five control-plane logging types were enabled; real service streams were inspected. Application, dataplane, host and performance records arrived in their intended CloudWatch groups. Seven-day retention and customer-managed-key configuration were read back for all five groups. `live-native.json` records 12 checks.
- Classic enhanced Container Insights emitted current node CPU series; the native image is an actual CloudWatch `GetMetricWidgetImage` response. An exact-dimension Metrics Insights query against retained reference measurements returned the two node series with Complete status. This was a short collection interval, not a performance/SLO evaluation.
- The CW metric add-on was removed before the Prometheus profile. Actual Prometheus API evidence showed 23/23 targets UP and four business series. Grafana displayed the imported business dashboard. The separately owned Fluent Bit DaemonSet and trace-only ADOT pipeline were inspected.
- Metrics Server returned resource samples; the optional HPA had a numeric current CPU metric. An HPA scale-out was not demonstrated.
- Actual Pod observations showed exit code 7/backoff events and an OOMKilled termination. A sampled waiting-reason alert is not guaranteed to hold across rapid transitions; the separately named repeated-restart rule was included. Alertmanager received the workshop OOM/restart alerts.
- A selected node's kubelet was stopped through SSM after scheduling its restart. The 28-sample observation record includes Ready=Unknown, a pending then firing NodeNotReady rule, and Ready=True recovery. No EC2 stop was used.
- The autoscaler was given a projected token with the wrong audience. Actual E/F InvalidIdentityToken output was captured; its original template was restored. Five AWS TestMetricFilter cases used explicitly synthetic data. The genuine log-to-metric path, alarm transitions and record-only Lambda deliveries were separately observed.
- X-Ray returned both service names in one failed trace. Logs Insights returned both services under the same trace ID. Native Console screenshots and API-derived records are distinguished in `image-provenance.json`.
- The actual Firehose archive produced S3 objects. One object decoded into 183 records; an Athena query succeeded with two error-service result rows. This is a one-account storage copy path, not proof of cross-account centralization.
- Five fresh two-hop POSTs succeeded and all nodes were Ready after the fault experiments. See `recovery-live.json`.

## Environment restrictions and unexecuted scope

The sandbox denied AMP workspace creation (not just tagging), OAM reads and Organizations administration. AMP remote-write/query assets, two-account OAM Terraform and organization centralization guidance are supplied, but those three extensions were not executed live. Local Terraform validation does not establish their deployment. No claim of multi-account or cross-Region live success is made.

The sandbox also denied `t3.large` launches and Lambda reserved-concurrency configuration. The final run used permitted `t3.medium` workers and a record-only handler without a reserved-concurrency setting. The current AWS guides recommend OTel Container Insights and CloudWatch-agent OTLP for AWS destinations; this workshop deliberately teaches an explicitly selected classic metrics contract and a separate ADOT trace pipeline, with consolidation alternatives explained.

## Development corrections and reproducibility limits

Stages ran live with corrections: persistent journal path, autoscaler DRA read RBAC, E/F log-filter coverage, Grafana memory budget, Alertmanager route merging and recursive deletion of the dedicated Athena workgroup. Final collector/workload values were applied and recovery was verified. The exact-dimension Metrics Insights query update was separately executed against retained measurements after teardown; its dashboard configuration passed local Terraform validation. The final complete cloud sequence was not independently replayed from a second fresh checkout/cluster. The managed node AMI release and chart/add-on versions are recorded in `platform-versions-live.json`; the AMI selection and transitive Python dependencies are not a fully hash-locked supply chain.

CPU/memory saturation rule expressions were authored but sustained-load saturation was not demonstrated. Anomaly detection/composite configuration was deployed; a trained anomaly model or exhaustive incident-detection coverage was not established. Storage HA, enterprise SSO, full tenant isolation, in-cluster OTLP TLS and legal compliance were not tested or claimed.

## Website and source checks

The supplied reference Hugo theme/layouts/CSS/JavaScript/fonts were reused. Static builds, routes/assets and browser checks are recorded separately from AWS observations. All 33 pages loaded their images without JavaScript/HTTP errors; desktop/mobile checks, copy, image viewer/original size, Escape, search and sequential navigation passed. Localhost and GitHub-project-subpath builds passed their local-route checks; a fresh source ZIP was extracted, repackaged and independently built without the original workshop directory. The authored duration is a planning estimate, not measured learner time. No hosted GitHub workflow run, external repository or public publication is claimed.

## Cleanup

All **42 independent cleanup checks passed**. The exact recorded EKS cluster, node ASG/workers/root EBS, VPC/NAT/EIP, launch template, owned log groups, buckets, ECR repository, Firehose, Glue database, Athena workgroup, CodeBuild project, Lambda, EventBridge rule, alarms, SNS topic, IAM roles/OIDC provider and all four Terraform states were checked. See `evidence/cleanup.json`.

The log KMS key is **PendingDeletion** with its seven-day waiting period; this is not immediate key erasure. AWS-managed service-linked roles and service-managed historical metrics/traces may remain. No AMP workspace was created, and no OAM/Organizations deployment was performed. Only recorded workshop resources were removed; pre-existing account resources were not targeted.

Temporary Console/Grafana browser login material and helper port-forwards were removed. The local Hugo preview remains available and serves static source/evidence independently of AWS.

## Diagram hierarchy review

All eight architecture views were revised to distinguish physical placement from logical flow. Pods are nested in worker nodes, private subnets and VPCs; kubelet, CRI files and journal remain host resources. Managed endpoints are outside workload VPCs. Kubernetes Services are labeled as logical objects. Scheduling and omitted replicas are explicitly illustrative, not a live placement record.

OAM link/sink associations and organization rule configuration use dashed connectors rather than data forwarding hops. The archive shows one S3 bucket with separate prefixes and a decoder on the learner workstation outside the account. Prometheus includes its local TSDB; AMP remote write is optional and ADOT remains trace-only. Native and Prometheus metric paths are alternatives.

`python3 scripts/build-diagrams.py` enforces containment, Pod ancestry, orthogonal routes and enclosing-frame proportions. `python3 scripts/check-diagrams.py` checks all eight draw.io/SVG geometry pairs, edge references and routes against unrelated icons; results are in `evidence/diagram-review.json`. Desktop/mobile page and image-viewer observations are in `evidence/diagram-browser.json` and `diagram-page-*.png` / `diagram-viewer-*.png`. These are local presentation checks; no new AWS resources were deployed for this revision.
