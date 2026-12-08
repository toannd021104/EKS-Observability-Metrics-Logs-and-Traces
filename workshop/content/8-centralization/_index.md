---
title: "8. Design centralized access and storage deliberately"
weight: 80
---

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
