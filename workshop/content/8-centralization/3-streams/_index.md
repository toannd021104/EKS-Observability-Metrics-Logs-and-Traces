---
title: "8.3 Compare subscriptions, streams and downstream stores"
weight: 30
---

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
