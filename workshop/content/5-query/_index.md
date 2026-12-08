---
title: "5. Query evidence and visualize the right signal"
weight: 50
---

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
