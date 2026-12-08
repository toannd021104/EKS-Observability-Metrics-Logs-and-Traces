# Amazon EKS Logging, Monitoring & Observability

A complete English Level 300 workshop using the supplied Layered EKS Security Hugo interface. See `VERIFICATION.md` for observed results and limits.

## Preview and source

```bash
python3 scripts/install-tools.py
python3 scripts/package-lab.py
.local/bin/hugo server --source workshop --bind 127.0.0.1 --port 1393
```

Open http://localhost:1393/. All prerequisites and cloud actions begin in Preparation; previewing the website provisions no AWS resources.

## Learner path

- [Amazon EKS Logging, Monitoring & Observability](workshop/content/_index.md)
- [1.1 Select collectors without duplicating ingestion](workshop/content/1-architecture/1-modes/_index.md)
- [1. Explain the telemetry architecture](workshop/content/1-architecture/_index.md)
- [2.1 Provision a bounded EKS foundation](workshop/content/2-preparation/1-foundation/_index.md)
- [2.2 Establish the two-hop business baseline](workshop/content/2-preparation/2-baseline/_index.md)
- [2. Establish the environment](workshop/content/2-preparation/_index.md)
- [3.1 Enable and interpret control-plane logs](workshop/content/3-logging/1-control-plane/_index.md)
- [3.2 Build a single enriched, buffered Fluent Bit pipeline](workshop/content/3-logging/2-fluent-bit/_index.md)
- [3.3 Preserve Events and observe the real autoscaler](workshop/content/3-logging/3-events-autoscaler/_index.md)
- [3. Collect logs at the correct layer](workshop/content/3-logging/_index.md)
- [4.1 Collect native metrics with Container Insights](workshop/content/4-metrics/1-cloudwatch/_index.md)
- [4.2 Switch to one Prometheus scraper and Grafana](workshop/content/4-metrics/2-prometheus/_index.md)
- [4.3 Remote-write to Amazon Managed Service for Prometheus](workshop/content/4-metrics/3-amp/_index.md)
- [4.4 Distinguish autoscaling resource metrics from monitoring](workshop/content/4-metrics/4-resource-api/_index.md)
- [4. Understand and collect metrics](workshop/content/4-metrics/_index.md)
- [5.1 Query recent logs, metrics and contributors](workshop/content/5-query/1-live-queries/_index.md)
- [5.2 Archive through Firehose and query decoded records with Athena](workshop/content/5-query/2-archive/_index.md)
- [5. Query evidence and visualize the right signal](workshop/content/5-query/_index.md)
- [6.1 Count autoscaler errors and prove the alarm path](workshop/content/6-alerting/1-autoscaler/_index.md)
- [6.2 Diagnose application, Pod and node failures](workshop/content/6-alerting/2-faults/_index.md)
- [6.3 Review anomaly detection, composites and automation](workshop/content/6-alerting/3-automation/_index.md)
- [6. Turn observations into useful actions](workshop/content/6-alerting/_index.md)
- [7. Trace the business request across services](workshop/content/7-tracing/_index.md)
- [8.1 Share regional access through OAM](workshop/content/8-centralization/1-oam/_index.md)
- [8.2 Replicate new logs with organization centralization](workshop/content/8-centralization/2-org-logs/_index.md)
- [8.3 Compare subscriptions, streams and downstream stores](workshop/content/8-centralization/3-streams/_index.md)
- [8. Design centralized access and storage deliberately](workshop/content/8-centralization/_index.md)
- [9.1 Review security, IAM and networking](workshop/content/9-operations/1-security/_index.md)
- [9.2 Diagnose the pipeline before changing permissions](workshop/content/9-operations/2-troubleshooting/_index.md)
- [9.3 Control cost without erasing useful evidence](workshop/content/9-operations/3-cost/_index.md)
- [9.4 Remove resources and verify the boundaries](workshop/content/9-operations/4-cleanup/_index.md)
- [9.5 Read the verification record and defend the result](workshop/content/9-operations/5-verification/_index.md)
- [9. Operate and defend the design](workshop/content/9-operations/_index.md)

## Repository structure

- `labs/foundation`: isolated VPC/EKS/IRSA/log groups/KMS/ECR/optional AMP.
- `labs/build`: optional managed CodeBuild path when local Docker is unavailable.
- `labs/app`, `labs/fluent-bit`, `labs/adot`, `labs/prometheus`: business workload and collectors.
- `labs/alerts`, `labs/archive`, `labs/oam`: independently owned optional infrastructure.
- `architecture`: synchronized editable draw.io and geometry model; rendered SVGs are bundled with lessons.
- `scripts/author-content.py`: canonical learner prose; regenerate pages after editing it.
- `evidence`: intentionally sanitized observed results. `.local/` holds private/runtime material and is excluded.

## Source and evidence

Read [SOURCES.md](SOURCES.md), [VERIFICATION.md](VERIFICATION.md), [THIRD_PARTY.md](THIRD_PARTY.md), and [versions.json](versions.json). Official documentation was checked on 2026-12-06. No claim of production certification, HA, legal compliance or AWS endorsement is made.

## Publication

The Pages workflow is prepared, but publication is not performed automatically. On a clean checkout, generate the source ZIP before building so the sidebar download is available. No external repository URL is invented.
