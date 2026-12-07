---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-observability'
tags: ["EA"]
---

# Service Monitoring | From Service Availability to Business Health

Even if all APIs return success, customers may still claim that the system is unusable. An export task queues for half an hour, shared rules never take effect, and approvals stall at a node with no one handling them—these issues will not all manifest as HTTP 500.

Monitoring enterprise applications requires observing results along business paths. Especially in multi-tenant, configurable systems, a normal global average does not imply that every customer is operating normally.

## 1. Determining Observation Targets from Business Paths

First, select a small number of critical paths, such as login, task query, approval submission, and export delivery. For each path, simultaneously define what constitutes success, who is affected, and how long a wait period constitutes an exception.

| Path | API-side Signal | Business-side Signal |
| --- | --- | --- |
| Task Query | Error rate, latency, timeout | Whether the availability query returns promptly |
| Approval Submission | Acceptance rate, transaction failure | Whether it enters the expected node, and how long it waits |
| Data Export | Whether the request is accepted | Whether the file can be delivered within the committed time |
| Shared Rule Publication | Publication request result | Recalculation completion ratio, effectiveness delay |

An example target can be defined for the export: "Interactive export that complies with scale limits, with 99% reaching downloadable status within five minutes." This value merely illustrates how to define a target; it is not a measured recommendation. The data volume, observation window, and failure definition should be specified, and cancellation, expiration, and permission revocation should be treated as separate outcomes.

If only the time taken to complete tasks is tracked when observing unfinished tasks, this will obscure the backlog. It is also necessary to observe the age of the oldest pending tasks, the age of running tasks, and the number of tasks that have exceeded their deadline but remain incomplete.

## 2. Metrics, Logs, and Call Chains Each Serve Their Own Purpose

Metrics are suitable for identifying trends and triggering alerts, logs are suitable for recording specific events, and call chains help understand cross-service paths. OpenTelemetry provides a systematic explanation of these signals and how they are related; it offers standardized capabilities for collection and transmission, but it does not decide for us what constitutes business success. [OpenTelemetry Observability Primer](https://opentelemetry.io/docs/concepts/observability-primer/)

[![After the request enters the API, tasks and events are written; results are generated via a queue and worker processes. Metrics detect anomalies; logs and call chains are correlated with tasks for troubleshooting.](media/ea-observability.svg)](media/ea-observability.svg)

A single request may carry `request_id` and link context, and the backend task may then associate `job_id`, `instance_id`, or a shared rule version. During asynchronous consumption, context should be carried forward according to actual semantics or link associations should be established; the connection must not be completely lost simply because queues are crossed.

The tenant ID can be used as a controlled log and trace attribute, but it is not an authorization credential. Telemetry data may also contain customer names or business content, and masking, permissions, and retention controls should be implemented. The integrity requirements for business auditing also differ from diagnostic sampling; see [Security and Auditing](ea-security-audit.md) for details.

## 3. Multi-Tenant Observability and Metric Baseline

Intuitively, adding tenant, user, project, and task IDs to each metric would allow viewing across any dimension. However, combinations of these dimensions would generate a large number of time series, and the collection and query costs could become unmanageable. Prometheus explicitly warns against directly using unbounded high cardinality values such as user IDs as labels. [Metric and Label Naming](https://prometheus.io/docs/practices/naming/)

A more appropriate approach is hierarchical observation: service-level metrics use operations, results, deployments, and limited plan tiers; tenant-level experience is provided through controlled event aggregation or dedicated analytics storage; specific records are routed to permission-controlled logs and trace links. For tenant metrics that are truly necessary, a limited list or explicit budget may be adopted, rather than defaulting to expanding all tenants.

For example, if only the overall P95 is considered, a small tenant may still be overwhelmed even if all of its instances experience timeouts. The error rate distribution within the tenant window, the number of affected tenants, and diagnostic entry points for identified anomalous tenants can be added. Concurrently, throttling and resource quotas should be monitored to distinguish between shared resource contention and business configuration issues.

## 4. For asynchronous links, observe the final result

The queue length alone is insufficient. High throughput over a short period may result in a very long queue that empties quickly; a small number of difficult-to-process tasks may also cause long-term blocking. The consumption rate, oldest message age, retry count, dead-letter messages, and final completion rate should all be monitored simultaneously.

Shared recalculation can record the target version, processed scope, failed batches, and the discrepancy from the currently effective version. Approval can record both the time pending manual processing and the time when system execution encountered exceptions, thereby preventing users who have not yet approved from being erroneously reported as service failures.

Metric names can use the following example; specific buckets and tags should be designed according to the actual distribution:

```text
export_jobs_total{result="completed|failed|cancelled"}
export_job_duration_seconds
export_oldest_pending_age_seconds
sharing_rebuild_pending_records
sharing_rebuild_oldest_age_seconds
workflow_transition_failures_total{reason="conflict|invalid_state|dependency"}
```

The enum in the example represents finite label values, and it does not require literal insertion of strings with vertical bars. When using a histogram for duration, appropriate binning should be selected; cross-instance aggregation should also employ aggregable data, and one cannot simply average the P95 values across individual nodes.

## 5. Alerts Should Point to User Impact and Executable Actions

The CPU increase is worth monitoring, but whether to immediately alert the on-call personnel depends on whether it affects service targets or is about to deplete resources. The alarm message should at least specify the scope of impact, duration, associated deployment, current backlog, and troubleshooting access point.

Short-window detection catches spikes, while long-window detection prevents persistent minor failures from being overlooked. Tiered alerts can be configured based on the error budget consumption of service targets, but thresholds should be calibrated using historical traffic and failure drills. Low-traffic paths also require synthetic probing or absolute failure conditions; relying solely on percentages is insufficient.

When multiple downstream exceptions are caused by the same root cause, duplicate notifications should be aggregated and suppressed. Each alert requiring manual response should have an owner and an operational procedure, with clear recovery validation: queue consumption resumption does not equate to backlog clearance, and a decrease in HTTP error rate does not equate to files having been delivered.

## 6. How to Troubleshoot a Single Shared Latency

Assume that after a customer publishes a sharing rule, new members still cannot see tasks. First, verify whether the rule has been accepted and what the target version is; then check the recalculation progress, the oldest queue age, and failed batches. Trace along task associations to locate the execution chain, and confirm whether it is affected by field conversion errors or resource constraints from a hot tenant.

Next, verify the effective version used by the query, the member group relationships, and the permissions cache. Recalculating successfully but the cache not being invalidated is a different fault from the recalculating not executing at all. After the fix, use a controlled account to validate both the allow and deny sides to confirm that authorization was not expanded in order to restore access.

Release versions, metadata modifications, and tenant configuration changes should be recorded in retrievable change logs to aid in identifying relevance. Relevance does not equate to causation; conclusions still require validation through error messages, input samples, and replay.

## 7. Starting from the Minimum Viable Observability

In the first phase, key request metrics, structured error logs, task status, and backlog monitoring can be completed first, followed by the addition of cross-service tracing and tenant diagnostics. The collection components, storage, and alerting pathways themselves also need to be monitored; otherwise, gaps in observability may be mistakenly perceived as system recovery.

SaaS can centrally manage telemetry; standalone deployments should support customers specifying storage and collection scopes, clearly defining which diagnostic data is permitted for external transmission. Sampling rates, log volumes, and retention periods also require budgeting.

Service monitoring should ultimately help the team quickly answer: which customers are affected, which business segment was not completed, why it occurred, and whether recovery has been achieved after remediation. Infrastructure metrics are important inputs, but business outcomes provide the complete context.

---

[Series Overview](ea-index.md) · Previous: [Localization Time Zone](ea-i18n-timezone.md)
