---
title: "6.2 Diagnose application, Pod and node failures"
weight: 20
---

## Compare competing explanations

Start with a successful two-hop POST and enable Prometheus/AMP mode for the supplied Kubernetes-state rules. Keep the event watcher and Fluent Bit running. Generate one application failure with `POST /orders?fail=1`; this produces HTTP 500 while both Deployments can remain Ready. That is different from container unavailability.

```bash
source scripts/env.sh
kubectl apply -f .local/rendered/faults.yaml
kubectl get pods -n obs-faults -w
```

The quota limits the separate fault namespace. `crash` exits with code 7; `oom` allocates more than its 48 MiB limit. Wait for actual state transitions before querying:

```bash
kubectl logs crash -n obs-faults --previous
kubectl get pod oom -n obs-faults -o jsonpath='{.status.containerStatuses[0].lastState.terminated.reason}'
kubectl describe pod oom -n obs-faults
```

Expected: repeated process exit/backoff for `crash`; `OOMKilled` plus restart for `oom`. A Pod can still show phase `Running` while a container is terminated or repeatedly restarting; inspect container state and readiness. Exit 137 alone is not conclusive evidence of memory pressure. Compare the termination reason, configured limit and container/node observations. Backoff is a restart delay, not the original cause.

| Symptom | First evidence | Competing explanation to test |
| --- | --- | --- |
| HTTP 500, Pods Ready | Same trace ID in API/inventory logs and spans | Dependency failure rather than failed scheduling |
| CrashLoopBackOff | Previous log and termination code | Process exit vs liveness failure vs OOM |
| OOMKilled | Last termination reason, restart increase, memory limit | Container limit vs node-level pressure |
| Pod Pending | Events, requests, taints and placement | Insufficient capacity vs unsatisfiable constraints |
| Node NotReady/Unknown | Node conditions, kubelet heartbeat/journal, SSM reachability | Heartbeat loss vs actual host loss |
| CPU/memory saturation | Usage divided by explicitly chosen limit/capacity | High requests/reservations are not actual usage |

The CrashLoop waiting-reason rule depends on a sampled state; brief transitions or interrupted kubelet reporting can prevent a long `for` window from holding. A separate `WorkshopRepeatedRestarts` rule checks restart increases and requires inspection of the termination cause. It detects repeated restarts, not proof that the reason field was always CrashLoopBackOff. The supplied Prometheus rules also include CPU/memory saturation but do not automatically create sustained load. Explain each rule's labels, denominator, missing series and evaluation window before treating a firing alarm as an incident.

## Optional node readiness fault

This requires foundation `enable_ssm_node_lab=true`, an online SSM agent, at least two Ready workshop nodes and no unrelated workloads on the selected node. Select a real node name from `kubectl get nodes`:

```bash
.local/venv/bin/python scripts/node-fault.py --node YOUR_WORKSHOP_NODE
.local/venv/bin/python scripts/node-fault.py --node YOUR_WORKSHOP_NODE --execute
kubectl get nodes -w
```

The first command is a dry-run. The second uses SSM to schedule a systemd kubelet restart after 180 seconds **before** stopping kubelet. It stops no EC2 instance and performs no drain. Existing containers can continue while heartbeat reporting stops; Ready may become Unknown only after the node-monitor grace interval. Observe the transition, the rule window and eventual recovery. If SSM is offline, stop this exercise. If automatic recovery fails, use SSM `systemctl start kubelet`; do not terminate the instance as the first diagnostic action.

Delete the fault namespace and repeat the successful business POST. Recovery requires restored node Ready and application functionality; an alarm resolving alone is insufficient.

## Inspect the reference execution

![Reference execution](pod-fault-record.png "Actual Kubernetes termination observations, rendered as an execution record.")

![Reference execution](node-fault-record.png "Actual node-condition and Prometheus rule observations: heartbeat loss, pending/firing and recovery; this is not an EC2 stop.")

![Reference execution](prometheus-alerts-live.png "Actual Prometheus alert UI. Evaluate current state and the timestamped report rather than expecting every rule to fire simultaneously.")

These observations were captured before teardown. Use your own resource names and current timestamps when repeating the lab.
