---
title: "3. Collect logs at the correct layer"
weight: 30
---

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

## Inspect the reference execution

![Reference execution](log-groups-live.png "Actual CloudWatch Console log groups and one-week retention; cropped to omit the account menu.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
