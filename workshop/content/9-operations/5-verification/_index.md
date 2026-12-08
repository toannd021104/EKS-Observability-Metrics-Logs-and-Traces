---
title: "9.5 Read the verification record and defend the result"
weight: 50
---

## Expected results and observations are different records

The `evidence/` directory and root `VERIFICATION.md` record the checks performed for this build. Do not interpret an authored command, diagram or unit-test fixture as proof of a deployed AWS feature. Screenshots identify their actual source; architecture diagrams are explanations, not console evidence.

| Objective | Required evidence |
| --- | --- |
| Business continuity | Two-hop POST succeeds before changes and after recovery |
| Control-plane logging | All five types enabled, actual current streams/records inspected |
| Worker logging | A new app record with metadata and selected journal records reach their intended groups |
| Native metrics | Current Container Insights measurements for the workshop cluster |
| Prometheus/Grafana | Expected targets UP and current app/object-state series visualized |
| AMP | A current workspace query result, not just remote_write configuration |
| Fault diagnosis | Actual termination/state reasons and recovery; competing explanations considered |
| Autoscaler alert | Genuine source error, matched record, metric, state history and action |
| Trace correlation | Both services in one trace and matching log trace IDs |
| Archive | New S3 object, decoded rows and an Athena result |
| OAM / organization rule | Eligible account setup plus real source/destination evidence; otherwise disclose unexecuted |
| Cleanup | Output-ID-based absence checks and retained/scheduled items explicitly identified |

**Independent assessment:** implement a new application warning rule with a passing and a nonmatching test; predict its behavior under stopped ingestion. Diagnose an unseen injected issue without relying on the expected screenshot. Finally, explain why OAM access sharing would not satisfy a requirement to retain an independent copy in a security account.

For a customer recommendation, connect scope, evidence, cost, data boundaries and operational ownership. Passing this workshop's checks establishes the tested observations in the stated environment; it does not establish production HA, complete attack detection or legal compliance.
