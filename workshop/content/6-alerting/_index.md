---
title: "6. Turn observations into useful actions"
weight: 60
---

## Decide what an alert should cause someone to do

A static threshold is appropriate for a clearly forbidden or actionable event. Anomaly detection estimates expected behavior from historical data; a new sparse metric may not yet support a useful model. A composite alarm combines alarm states; it does not merge raw samples or magically diagnose causality.

![Two alarm delivery branches](alerts.svg "SNS is an alarm action. EventBridge separately receives alarm-state events and invokes the record-only Lambda; SNS is not an automatic intermediate hop to EventBridge.")

The [autoscaler lesson](1-autoscaler/_index.md) builds a log-derived metric and tests true/false cases. The [fault lesson](2-faults/_index.md) connects Kubernetes state metrics and logs to CrashLoopBackOff, OOM and node readiness. The [automation lesson](3-automation/_index.md) deliberately records events rather than rebooting nodes or scaling on an unproven diagnosis.

Prometheus rules run in the Prometheus profile and send firing/resolved alerts to Alertmanager. Alertmanager groups, routes, inhibits and deduplicates notifications; it does not scrape nodes. The local receiver in this lab retains observable alert state without sending email/Slack. Helm merges configuration maps. Replacing receivers while retaining an inherited child route can leave an undefined receiver and prevent Alertmanager reconciliation. The supplied `route.routes=[]` intentionally clears default child routes; verify the Alertmanager status conditions and received alerts, not only a successful Helm exit. Production receiver routing, credentials, silences and escalation ownership need a separate design. See [Prometheus alerting](https://prometheus.io/docs/alerting/latest/overview/).

Thresholds and `for` durations in the lab are proposed teaching values, not validated production SLOs. A finite fault set cannot establish that every real incident will be detected.
