---
title: "8.2 Replicate new logs with organization centralization"
weight: 20
---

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
