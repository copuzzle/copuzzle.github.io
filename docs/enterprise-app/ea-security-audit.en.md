---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-security-audit'
tags: ["EA"]
---

# Security and Auditing | Preventing Unauthorized Access and Explaining What Happened

After implementing proper login and permissions, data breaches can still occur in enterprise applications. Interfaces are filtered by tenant, but the export task is missed; database queries are correct, yet the cache key is shared by two tenants; attachment download links remain valid for an extended period, allowing access even after a member leaves the organization.

These issues indicate that security boundaries must extend along the data flow. Auditing, in turn, needs to answer: who did what at these boundaries, why did the system allow it, and what was the final outcome.

## 1. Viewing the Issue from Assets and Entry Points

Projects and tasks are just a portion of this; attachments, exported files, integration keys, and audit logs themselves also need to be protected. Entry points are not limited to web pages—they also include open APIs, background tasks, external callbacks, and operations and maintenance tools.

Authentication confirms the subject, authorization determines the scope of operations, isolation and protection enforce boundaries down to infrastructure, and auditing preserves traceable facts. The preceding [Identity](ea-identity.md), [ABAC](ea-permission-abac.md), and [Sharing](ea-data-access.md) address some issues; here we focus on boundaries that are prone to being lost across components.

OWASP's [Multi-Tenant Security Guide](https://cheatsheetseries.owasp.org/cheatsheets/Multi_Tenant_Security_Cheat_Sheet.html) includes databases, caches, storage, and tasks within the scope of isolation, and emphasizes that tenant context should be validated on the server side. Below, these principles are translated into a design for an export scenario.

[![Verified tenant context spans business services, databases, caches, search, files, and queues; critical behaviors are routed to a separate, controlled audit store.](media/ea-security.svg)](media/ea-security.svg)

## 2. Each data path requires isolation

| Location | Easily Overlooked Boundaries | Example Measures |
| --- | --- | --- |
| Database | Batch APIs or background tasks missing filtering | Unified access entry point with tenant condition; add database isolation per architecture |
| Cache | Mixing results for the same record ID or different permissions | Keys include the tenant, entity, and required version that determine the result |
| Search | Global search first, then source-side filtering | Isolate search scope; validate current access before returning results |
| Files | Long-term access possible after path or link leakage | Authorize downloads; control signature link expiration and delivery method |
| Message Queue | Consumers blindly trusting the tenant ID in messages | Validate trusted production paths and consumption operation eligibility |

Random IDs can reduce the convenience of enumeration, but they are not permission checks. Placing files in a tenant directory does not automatically provide access control; what actually provides protection are storage policies, access credentials, and application authorization.

For highly sensitive files, if immediate revocation of permissions is required, issuing a standalone download link may not meet the requirement. An alternative approach is to enable downloads via an application proxy, or to use an access gateway that supports real-time invalidation. Data that has already been downloaded to the user's device cannot be reclaimed through server-side permission revocation.

Cross-tenant access by platform operations personnel should go through a dedicated entry point, using clearly defined scopes, temporary authorization, and operational reasons. Customer administrators do not inherently possess platform administrator capabilities. When acting on behalf of a user, both the actual operator and the entity being represented must be recorded simultaneously, to prevent audit trails from only showing the substituted user.

## 3. Minimum Structure of Audit Records

The following is a logical event for an export request, not a fixed format per a specific compliance standard:

```json
{
  "event_id": "ev-42",
  "event_type": "export.requested",
  "occurred_at": "2026-12-07T04:00:00Z",
  "tenant_id": "tenant-a",
  "actor": {"account_id": "a17", "member_id": "m23"},
  "target": {"type": "export_job", "id": "job-8"},
  "action": "export",
  "result": "accepted",
  "authorization": {"policy_version": 12, "reason_code": "project-member"},
  "request_id": "req-9"
}
```

Source address, authentication method, proxy relationship, and change summary can also be recorded as needed. `occurred_at` denotes the event occurrence time; `received_at` is recorded only during centralized receipt. Do not rely on timestamps from different machines to construct absolute order. Intra-business order can use entity version or sequence number.

Business change history focuses on how fields evolve, security events focus on login or access risks, and diagnostic logs focus on execution details. They can be correlated, but their purposes and retention policies differ. Passwords, complete tokens, or unnecessary personal data should not be written directly into logs; user input should also undergo secure coding to prevent log injection. [OWASP Logging Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html)

## 4. What to Do If Business Operations Succeed But Audit Writes Fail

Directly requesting the remote audit service may result in the business submission succeeding or the audit request timing out. For business changes that must be recorded, audit events or an outbox can be written within the same database transaction and then asynchronously sent to a separate store. If local audit records cannot be persisted either, the operation should be rolled back or prevented from continuing in accordance with the policy for that operation.

Rejected logins have no business transactions to rely on; a separate reliable security event pathway can be used, along with monitoring for collection failures. Reliability must be defined separately for different events. It is not feasible to require all logs to enter business transactions, nor can "best-effort delivery" satisfy strong audit requirements.

Use a unique event ID for deduplication during delivery, and save the resubmission progress. Independent storage provides access isolation, archiving, and retention controls. The ordinary "append write" method is insufficient to prevent database administrators from making modifications; it requires a combination of least-privilege principles, independent management, immutable storage, or tamper-proof detection. A hash chain can help detect certain modifications, but if an attacker can rewrite the entire chain and the verification anchor, it still does not provide independent credibility.

The retention period should be determined based on data category and contractual requirements. When deletion requirements exist, direct identity information in audits may be reduced, or identity mapping may be separated from events; whether retention is permitted and for how long requires business and compliance justification, and "audit" cannot be used as a rationale for indefinite data retention.

## 5. Ensuring a Single Export Forms a Complete Chain of Evidence

A single export can record: user request, backend initiation, permissions review, file generation, download authorization, and actual download result. Each event uses the same `job_id` for association, but maintains independent results, avoiding phrasing "request has been accepted" as "user has obtained data".

If permissions are revoked during execution, the task may be canceled or rejected at the delivery stage. The result file should have an expiration period and a recycle task, with audit retention documenting the reason for cancellation. Download failures must also distinguish between authorization denial, file expiration, and network interruption.

During troubleshooting, administrators can trace the chain to view the member status, policy version, data scope, and executing entity at that time. Users may query records within their own tenant; cross-tenant queries by platform auditors require separate authorization; querying and exporting audit data themselves are also sensitive actions.

## 6. Deployment patterns alter responsibility boundaries

SaaS can centrally maintain audit storage and keys; independent deployment by customers may require integration with an existing logging platform. The event structure and delivery interface should remain stable, with target storage, credentials, and retention configuration treated as adaptation points, while also providing monitoring for delivery failures and backlogs.

The goal of security and auditing is to ensure access control holds across all pathways, and to leave sufficient explanatory facts for critical actions. What truly needs to be verified is: a single denied privilege escalation request does not result in data being obtained; a single successful sensitive operation allows the responsible entity to be traced; and if the collection pipeline fails, someone is aware of it.

---

[Series Overview](ea-index.md) · Previous: [Approval and Processes](ea-workflow.md) · Next: [Forms and Views](ea-forms-views.md)
