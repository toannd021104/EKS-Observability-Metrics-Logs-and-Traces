---
title: "9.3 Control cost without erasing useful evidence"
weight: 30
---

## Match retention and collection to a question

CloudWatch ingestion/storage/query scans, Container Insights observations, custom metrics/alarms, X-Ray tracing, AMP samples/series, NAT/data transfer and archival copies have distinct cost drivers. No fixed dollar estimate is promised without current Region prices and measured volume. Check the [AWS pricing pages](https://aws.amazon.com/cloudwatch/pricing/) and account cost tools for the actual run.

- Keep the metric-owner matrix explicit; repeated collection is both a cost and an interpretation problem.
- Start with seven-day log retention for the disposable lab. Classify audit, operational and application data separately before choosing production retention.
- Bound metric labels. The app uses service/route/status; request/order/trace IDs belong in logs/traces rather than metric dimensions.
- Start with 30-second Prometheus scraping and a small sampling volume. Faster scrapes require a decision about diagnostic value and ingestion/storage cost.
- Use narrow log groups and time ranges in Logs Insights. Auto-refreshing broad queries repeatedly scans data.
- The lab samples all traces to make correlation repeatable at low traffic. Review head/tail sampling and retention at production request rates.
- S3 raw and curated copies plus Athena result objects all need lifecycle rules. Seven-day lab expiry is a backstop, not proof of deletion now.
- One NAT avoids a per-AZ HA design but still incurs hourly/processing charges; interface endpoints also have costs. Compare the actual traffic and availability requirements.

**Hands-on calculation:** count bytes ingested for a controlled five-minute workload, the number of active metric series and spans, and query bytes scanned. Estimate a monthly workload using stated traffic/retention assumptions. Label that projection as an estimate; do not present it as an observed bill.

An ingestion outage that reduces cost is not optimization. Keep a signal-health indicator and prove that the remaining telemetry still supports the defined diagnostic tasks.
