---
title: "5.2 Archive through Firehose and query decoded records with Athena"
weight: 20
---

## Storage centralization is a data-format problem too

The subscription receives CloudWatch **delivery envelopes**, compressed with gzip. It does not receive a clean table of application JSON objects. This lab preserves the bytes in S3 through Firehose, then explicitly decodes selected objects into newline-delimited rows for Athena. Managed Firehose decompression/message extraction is another option; it requires reviewed processing configuration and schema handling.

![Archive and decode before querying](archive.svg "The decoder is a learner-run script, not a hidden Lambda. The raw and curated prefixes hold different formats.")

```bash
source scripts/env.sh
export TF_VAR_region="$AWS_REGION" TF_VAR_cluster_name="$CLUSTER_NAME"
terraform -chdir=labs/archive init
terraform -chdir=labs/archive plan -out=../../.local/archive.tfplan
terraform -chdir=labs/archive apply ../../.local/archive.tfplan
terraform -chdir=labs/archive output -json > .local/archive-outputs.json
```

The module creates a private SSE-S3 bucket, Firehose delivery stream, subscription on the application group, a Glue table and an Athena workgroup with a 100 MB per-query cutoff. Existing logs are not replayed. Generate new business traffic, wait beyond the configured buffering interval and list `raw/` in the bucket from the output. A configured subscription without delivered objects is not verification.

Download **one actual object** to `.local/raw.gz`, then:

```bash
.local/venv/bin/python scripts/curate-archive.py .local/raw.gz .local/curated.ndjson
```

The decoder handles concatenated gzip members and CloudWatch DATA_MESSAGE envelopes, skipping control messages. Upload the NDJSON under `curated/` in the same bucket. Each row preserves `event_id`, timestamp, source account, group, stream and message. Retries may produce duplicates; use event IDs when deriving counts.

In Athena, choose the module's workgroup/database and run:

```sql
SELECT source_account, json_extract_scalar(message, '$.data.service') AS service,
       count(DISTINCT event_id) AS distinct_events
FROM logs
WHERE json_extract_scalar(message, '$.data.severity') = 'ERROR'
GROUP BY 1, 2;
```

Expected: rows only after new error records were delivered, decoded and uploaded. This is an archived event count, not a real-time alert. JSON SerDe requires the format documented in [Athena JSON guidance](https://docs.aws.amazon.com/athena/latest/ug/json-serde.html). Bound bytes, use curated partitions/columnar formats for larger deployments, and avoid leaving duplicate raw and curated copies indefinitely. [CloudWatch subscription delivery](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/SubscriptionFilters.html) explains its separate retry/delivery semantics.

## Inspect the reference execution

![Reference execution](athena-record.png "Recorded actual Athena query result after decoding a delivered S3 object; the source account identifier is redacted.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
