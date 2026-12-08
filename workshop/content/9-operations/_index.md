---
title: "9. Operate and defend the design"
weight: 90
---

## Close the customer and technical story

The evidence should now connect a business symptom to an identifiable producer, a working collection/export path and a justified diagnostic conclusion. The remaining work is to protect the telemetry system, control its cost, document limits and remove billable resources.

Continue through [security/networking](1-security/_index.md), [troubleshooting](2-troubleshooting/_index.md), [cost](3-cost/_index.md), [cleanup](4-cleanup/_index.md) and [verification](5-verification/_index.md).

For a Presales/SA review, ask who owns cross-account access, who can read audit/trace payloads, how long each data class must remain, what ingestion loss is acceptable, which regions may store it, and which team maintains collectors. Compare a native managed route, an operated Prometheus route and a managed Prometheus backend under the same workload and retention goals. A larger product list does not establish stronger observability.

A useful demonstration sequence is: successful two-hop order → injected dependency failure → matching trace/log evidence → aggregate error metric → alarm/action evidence → recovery → centralization boundary explanation → cleanup proof. Preserve timestamps and distinguish live screenshots from architectural illustrations.
