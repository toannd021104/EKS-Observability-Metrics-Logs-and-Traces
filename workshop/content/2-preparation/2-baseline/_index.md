---
title: "2.2 Establish the two-hop business baseline"
weight: 20
---

## A health endpoint is an insufficient business check

`/healthz` proves that a Python process can answer. `POST /orders` must also call inventory and receive a successful reservation. We use the latter before and after telemetry changes.

The image contains both services; `SERVICE_NAME` selects the role. No database or persistent inventory is implemented: this is a request-flow demonstration, not a durable order system. Build once, push to the workshop ECR repository, then deploy by immutable digest:

```bash
source scripts/env.sh
bash scripts/build-app.sh
kubectl apply -f .local/rendered/adot.yaml
kubectl rollout status deployment/adot -n observability --timeout=180s
kubectl apply -f .local/rendered/workload.yaml
kubectl rollout status deployment/inventory -n orders --timeout=180s
kubectl rollout status deployment/orders-api -n orders --timeout=180s
kubectl port-forward --address 127.0.0.1 -n orders svc/orders-api 8080:8080
```

Keep that port-forward in one terminal. In a second terminal at the repository root:

```bash
curl -fsS -X POST http://127.0.0.1:8080/orders
curl -fsS http://127.0.0.1:8080/metrics | head
```

Expected business response: a generated `order_id`, `inventory.reserved=true`, and one shared 32-character trace ID in the API and inventory response. IDs are dynamic; do not compare them with a screenshot. `/metrics` exposes request counts and duration buckets after traffic. It is a monitoring endpoint, not a durable transaction record.

If Docker is unavailable, use the isolated AWS CodeBuild alternative: export `TF_VAR_repository_url` from the foundation output, `TF_VAR_cluster_name` and `TF_VAR_region`; initialize/plan/apply `labs/build`, save its outputs as `.local/build-outputs.json`, then run `.local/venv/bin/python scripts/build-app-codebuild.py`. The helper uploads only the four application build files to the private source bucket, starts a bounded build, waits for success and records the ECR digest. This is an alternative to the local Docker build, not a second image requirement. CodeBuild uses privileged Docker inside its managed build environment and adds build/S3/log costs. Its role is limited to the source bucket, target repository and build log group. Destroy that optional module and its source object during cleanup.

The app runs unprivileged without an AWS role or service-account token. The trace collector alone uses its dedicated export role. OTLP gRPC is plaintext inside the cluster in this lab; a production design needs an explicit TLS/authentication and network-policy decision.

If image pull fails, inspect `kubectl describe pod` for the exact ECR/DNS/authentication error. If the business response fails while health succeeds, inspect the API log and inventory Service/endpoints before assuming an AWS permission issue. Return to this same POST after each fault and configuration change.
