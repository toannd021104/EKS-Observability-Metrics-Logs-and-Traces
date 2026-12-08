---
title: "Amazon EKS Logging, Monitoring & Observability"
weight: 0
---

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
