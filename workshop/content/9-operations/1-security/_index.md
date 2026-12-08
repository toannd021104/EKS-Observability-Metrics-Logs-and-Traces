---
title: "9.1 Review security, IAM and networking"
weight: 10
---

## Telemetry is sensitive operational data

Audit records, exception text, Pod metadata and trace attributes can contain identity, topology and application information. The supplied app logs generated IDs and no credentials/customer payload. That is a deliberate minimization choice, not a universal property of tracing. Redact at the producer where possible; masking a dashboard does not erase the stored record.

| Identity | Required responsibility | Deliberately absent |
| --- | --- | --- |
| Orders/inventory | No AWS export role; app service account token disabled | Direct CloudWatch/X-Ray/AMP write |
| Fluent Bit | Write named application/host/dataplane streams | Arbitrary group creation or infrastructure mutation |
| CW add-on agent | AWS-managed agent export policy for the native lab | Permissions on the application role |
| ADOT | X-Ray write operations | AMP/log export rights in the supplied pipeline |
| Prometheus | Optional workspace-scoped remote_write/query | General CloudWatch/EC2 write |
| Event watcher | list/watch Events | List Secrets or mutate Pods |
| Autoscaler | AWS discovery; tagged-ASG bounded capacity changes | Unrestricted capacity changes across accounts |
| Alarm Lambda | Write its own log records | Node restart or cluster mutations |

The managed CloudWatchAgentServerPolicy is broader than the custom Fluent Bit role; reduce it against the observed configuration for a production deployment. IRSA trust uses the exact subject and audience. IMDS restrictions help but do not make host-level agents an untrusted-tenant isolation boundary.

Private nodes need DNS and egress to the selected AWS APIs/image registries. The lab uses one NAT gateway instead of enumerating all VPC endpoints. A production private-only design must review Logs, Monitoring, STS, X-Ray, AMP, ECR API/DKR, S3, EKS and optional SSM endpoints and their Region-specific availability/policies. A VPC endpoint changes connectivity; it does not grant an IAM action.

No Ingress or LoadBalancer exposes Grafana/Prometheus/OTLP. Port-forwards bind only localhost. OTLP inside the cluster is plaintext; RBAC is not transport encryption. Adopt mTLS/authentication and enforced network policies where the threat model requires them, and test that the CNI actually enforces any policy before claiming isolation.

The log KMS key is workshop-owned. Removing/granting decrypt access and deleting a log group are separate operations. Deleting the key before retained logs expire can make investigations impossible. [CloudWatch KMS guidance](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/encrypt-log-data-kms.html).
