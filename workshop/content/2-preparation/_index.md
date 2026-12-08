---
title: "2. Establish the environment"
weight: 20
---

## Entry conditions and boundaries

Use a disposable AWS sandbox. The supplied `guru` profile refers to the author's Pluralsight environment; verify your current identity rather than assuming it is a permanent account. Organization administration and multiple accounts are not implied by sandbox access. The reference sandbox denies OAM/Organizations reads, `t3.large` launches, AMP tagging and Lambda reserved-concurrency configuration. Use `t3.medium`; if AMP creation is allowed but tagging is denied, explicitly set `tag_amp=false` and retain the workspace alias/state for ownership. This does not grant a denied API or change the organization policy. The lab handler has no reserved concurrency setting in that environment.

Use Terraform 1.13.x or another compatible 1.x release, Helm 3.20.x, Python 3.10+, Docker capable of building Linux amd64, AWS CLI v2 and a kubectl client within the supported server version skew. The authored cluster version is 1.35; the author's globally installed 1.37 client is **not** the prescribed 1.35 client. Install the matching client under `.local/bin` using `scripts/install-tools.py`.

```bash
python3 scripts/install-tools.py
python3 -m venv .local/venv
.local/venv/bin/pip install -r requirements-dev.txt
source scripts/env.sh
aws sts get-caller-identity
.local/venv/bin/python scripts/preflight.py
```

The installer verifies downloaded tool checksums. The preflight is read-only: it checks AWS identity, resolves a compatible CloudWatch 8.x add-on and validates configuration against the service-provided schema. If no compatible 8.x version is available, stop and revise the configuration; an older add-on may reject new fields. The exact chosen add-on version is recorded in `.local/cw-addon-version.txt`.

## Permissions and network needs

The provisioning identity needs scoped authority to create the named VPC/EKS/node groups, IAM roles and OIDC provider, CloudWatch log groups/KMS key, ECR and optional AMP workspace. Later modules need alarm/Lambda/EventBridge, Firehose/S3/Glue/Athena or OAM permissions. A sandbox denial is an execution constraint, not evidence that the architecture is unsupported.

The nodes use private subnets and one NAT gateway. Outbound HTTPS reaches image registries, STS, CloudWatch Logs/Monitoring, X-Ray, AMP and optional SSM. DNS must work. The public Kubernetes endpoint is restricted to your current `/32`; private access is enabled for nodes. The single NAT is a cost/availability simplification, not HA networking.

IRSA trust is bound to each exact namespace/service-account pair. The node role does not receive collector policies. The lab keeps the CNI policy on the node role as a documented bootstrap simplification; moving it to a dedicated identity is a production improvement. IMDSv2 with hop limit 1 reduces ordinary Pod access; host-network agents still require careful review. See [IRSA limitations](https://docs.aws.amazon.com/eks/latest/userguide/iam-roles-for-service-accounts.html).

All Terraform state, plans, kubeconfig, rendered account-specific YAML and ECR login data belong in ignored `.local/` or Terraform working directories. Do not publish those files or unrestricted trace/audit exports.

Continue with [foundation](1-foundation/_index.md), then [the business baseline](2-baseline/_index.md).
