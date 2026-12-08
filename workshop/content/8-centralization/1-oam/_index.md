---
title: "8.1 Share regional access through OAM"
weight: 10
---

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
