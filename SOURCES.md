# Sources and claim map

Official source review: 2026-12-06. This is an original workshop adapted from documentation, not an official AWS lab. Source inspection does not establish live feature availability or successful deployment.

| Source | Supports | Access/status |
| --- | --- | --- |
| [control-plane](https://docs.aws.amazon.com/eks/latest/userguide/control-plane-logs.html) | Five log types; managed export and existing history limits | 2026-12-06 / 200 |
| [kube-logging](https://kubernetes.io/docs/concepts/cluster-administration/logging/) | CRI stdout; node file rotation; logging architecture | 2026-12-06 / 200 |
| [metrics-pipeline](https://kubernetes.io/docs/tasks/debug/debug-cluster/resource-metrics-pipeline/) | Metrics Server and resource metrics API for HPA | 2026-12-06 / 200 |
| [kube-components](https://kubernetes.io/docs/concepts/cluster-administration/system-metrics/) | Kubelet, cAdvisor and component metrics | 2026-12-06 / 200 |
| [fluent-bit](https://docs.fluentbit.io/manual/pipeline/filters/kubernetes) | Metadata enrichment and merge behavior | 2026-12-06 / 200 |
| [fb-buffer](https://docs.fluentbit.io/manual/administration/buffering-and-storage) | Memory and filesystem backpressure | 2026-12-06 / 200 |
| [container-insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Container-Insights-metrics-EKS.html) | Metric names and dimensions | 2026-12-06 / 200 |
| [ci-install](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/install-CloudWatch-Observability-EKS-addon.html) | Chart/add-on features and supported configuration | 2026-12-06 / 200 |
| [amp-remote](https://docs.aws.amazon.com/prometheus/latest/userguide/AMP-onboard-ingest-metrics-existing-Prometheus.html) | SigV4 remote_write and ingestion | 2026-12-06 / 200 |
| [oam](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch-Unified-Cross-Account.html) | Regional cross-account access and source ownership | 2026-12-06 / 200 |
| [centralization](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CloudWatchLogs_Centralization.html) | Organization-wide log replication and new-data-only behavior | 2026-12-06 / 200 |
| [subscriptions](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html) | Subscriptions, delivery, compression and recursion risks | 2026-12-06 / 200 |
| [firehose](https://docs.aws.amazon.com/firehose/latest/dev/writing-with-cloudwatch-logs.html) | CloudWatch Logs envelope and Firehose behavior | 2026-12-06 / 200 |
| [logs-insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html) | Logs Insights QL syntax | 2026-12-06 / 200 |
| [metric-filter](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/MonitoringLogData.html) | Log-derived metric limitations | 2026-12-06 / 200 |
| [metrics-insights](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-metrics-insights-querylanguage.html) | Metrics Insights SQL syntax | 2026-12-06 / 200 |
| [anomaly](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/CloudWatch_Anomaly_Detection.html) | Training and expected-band limits | 2026-12-06 / 200 |
| [composite](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/Create_Composite_Alarm.html) | Alarm rule semantics | 2026-12-06 / 200 |
| [events](https://docs.aws.amazon.com/AmazonCloudWatch/latest/monitoring/cloudwatch-and-eventbridge.html) | Alarm-state change event delivery | 2026-12-06 / 200 |
| [ca](https://docs.aws.amazon.com/eks/latest/best-practices/cas.html) | Version matching, ASG discovery and IAM | 2026-12-06 / 200 |
| [adot](https://aws-otel.github.io/docs/getting-started/collector) | ADOT deployment and exporter pipelines | 2026-12-06 / 200 |
| [xray](https://docs.aws.amazon.com/xray/latest/devguide/xray-services-adot.html) | ADOT and X-Ray integration | 2026-12-06 / 200 |
| [irsa](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html) | Web identity and node credential caveats | 2026-12-06 / 200 |
| [cw-kms](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html) | KMS key policy and encryption context | 2026-12-06 / 200 |
| [athena](https://docs.aws.amazon.com/athena/latest/ug/json-serde.html) | JSON SerDe formats and newline record requirement | 2026-12-06 / 200 |
| [prom-alert](https://prometheus.io/docs/alerting/latest/overview/) | Rules, Alertmanager routing and state | 2026-12-06 / 200 |
| [otel-python](https://opentelemetry.io/docs/languages/python/instrumentation/) | Manual spans and context propagation | 2026-12-06 / 200 |
| [eks-versions](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions-standard.html) | Supported versions and release calendar | 2026-12-06 / 200 |

## Version and configuration provenance

Helm versions and archive digests in `versions.json` were resolved from the provider-maintained indexes. EKS add-on versions are resolved against the selected Kubernetes version/Region and their API configuration schema at runtime. A Helm chart version is not interchangeable with an EKS add-on version.

The lab pins ADOT v0.51.0, Cluster Autoscaler v1.35.0 and EKS 1.35. Python direct dependency pins were resolved from PyPI; transitive packages are not a full hash-locked software supply chain. ECR deployment uses a built image digest.

CloudWatch Observability 8.x default OTLP/Prometheus-monitor scraping was inspected and explicitly disabled in this architecture. Centralization new-data-only behavior and OAM regional access were checked against current documentation.

Third-party upstream documentation (Fluent Bit, Prometheus, OpenTelemetry) is used for its own components; no unsupported AWS endorsement is implied.
