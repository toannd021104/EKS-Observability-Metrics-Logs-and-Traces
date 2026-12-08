---
title: "4.3 Remote-write to Amazon Managed Service for Prometheus"
weight: 30
---

## A managed store does not automatically discover targets

AMP accepts Prometheus remote_write samples. The cluster still needs a scraper, target permissions, relabeling and an AWS identity. This profile reuses the existing Prometheus instance rather than adding an ADOT Prometheus receiver or a second agent.

Enable `enable_amp=true` in the foundation tfvars, review/apply the update, and refresh outputs:

```bash
terraform -chdir=labs/foundation plan -var-file=../../.local/foundation.tfvars.json -out=../../.local/amp.tfplan
terraform -chdir=labs/foundation apply ../../.local/amp.tfplan
terraform -chdir=labs/foundation output -json > .local/outputs.json
python3 scripts/render.py
.local/venv/bin/python scripts/metrics-mode.py amp
```

The rendered values annotate the exact `observability/prometheus` service account with its IRSA role and add `remoteWrite.url=<workspace>/api/v1/remote_write`, SigV4 Region and a bounded queue. Export permission is scoped to the workshop workspace. The role also has read permissions for an explicit query exercise; separate writer and reader roles in a production design.

Inspect Prometheus's remote-write metrics and collector logs. A remote-write configuration alone does not prove ingestion. Use **AMP → workspace → query** if available, or the supplied SigV4 CLI query helper:

```bash
.local/venv/bin/python scripts/query-amp.py 'sum(orders_http_requests_total)'
```

Expected: a successful AMP API response containing a current series from the workshop cluster after traffic. The helper assumes the workshop Prometheus role using a short-lived Kubernetes TokenRequest; the operator needs permission to create that token. It does not grant the global provisioning identity arbitrary AMP query access.

The two-hour local TSDB remains by design. Local Grafana is not automatically querying AMP. To demonstrate managed querying, preserve the AMP response and timestamp as separate evidence. See [AWS remote_write setup](https://docs.aws.amazon.com/prometheus/latest/userguide/AMP-onboard-ingest-metrics-existing-Prometheus.html). Watch cardinality, scrape frequency and remote queue failures; a long-lived backlog can create data loss when bounded resources are exhausted.
