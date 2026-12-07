---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-workflow'
tags: ["EA"]
---

# Approvals and Workflows | From Status Fields to Evolvable Business Execution

Adding a few statuses—`pending`, `approved`, and `rejected`—to the task often suffices to complete the first version of the approval. However, the customer will soon raise requests for conditional branching, multi-person co-signature, delegated approval, as well as "what should be done with documents that have already been submitted after the process is modified?".

The commonality among these requirements is that the system needs to preserve processes, not just results. It must be possible to recover and interpret who is waiting for whom, which version is being used, and which actions have already been executed.

Below, task completion approval is taken as the main thread. The table structure and state diagram are design examples and do not depend on a specific process engine.

## 1. First, determine which level needs to be achieved

The state machine describes allowed state transitions, the approval workflow adds personnel assignment and approval decisions, and the generic workflow may also include parallel orchestration, external activities, timers, and compensation.

A system that requires only confirmation from the project lead can initially implement an explicit state machine along with approval tasks. There is no need to provide arbitrary nodes, arbitrary scripts, and a full process language from the outset just in case of future requirements.

Phase 1 can explicitly define support only for sequential approval, conditional branching, co-signature, and manual forwarding. Rejecting configurations that are not supported at release is easier to maintain than encountering a deadlock halfway through execution.

[![Approval definitions are published as a fixed version, and instances run according to this version; pending approvals can be approved, rejected, or withdrawn, and resubmission generates a new round.](media/ea-workflow.svg)](media/ea-workflow.svg)

## 2. Definitions and instances must be separated

```text
workflow_definition(tenant_id, definition_id, version, status, schema)
workflow_instance(tenant_id, instance_id, definition_id,
                  definition_version, business_id, state, revision)
approval_task(tenant_id, task_id, instance_id, node_id,
              round, assignee_member_id, state)
workflow_event(tenant_id, event_id, instance_id, sequence, event_type, payload)
```

The definition describes "what the process should follow", while the instance records "where this transaction has progressed". Published definitions cannot be modified in place; new configurations produce new versions. Instances are bound to the version at the time of submission; if it is indeed necessary to migrate in-transit instances, explicit migration, compatibility checks, and auditing should be provided, rather than allowing old documents to automatically follow the new process.

When conditionally referencing custom fields, use stable field IDs and enforce type constraints. The approval amount can generate a business snapshot at submission time, but it must also be explicitly defined which current attributes need to be read during runtime. For example, the amount used as the basis for approval should typically be fixed, whereas whether the approver is still employed requires real-time verification.

Before deleting fields referenced by a process, check the dependencies on definitions and instances. The data and expression execution capabilities required by older versions also have their own retention periods.

## 3. Approval semantics are more important than node connections

| Action | Semantic meaning in this document | Content to be persisted |
| --- | --- | --- |
| Co-signature | Advance only after all valid approval tasks in the current round are passed | Participant snapshot, decision per person |
| Or-signature | The first valid decision completes this node | Winning decision, reason for cancellation of remaining tasks |
| Rollback | Roll back to a specific node or submitter | Target, reason, new round |
| Withdrawal | Initiated only by the submitter when allowed | Operator, withdrawal time |
| Forwarding or delegation | Grant processing authority to a designated member | Original owner, actual operator, source of authorization |

During the co-signature period, if someone leaves the organization, the system should not silently treat them as "approved." The request can be forwarded, paused, or placed in the administrator processing queue, but these options must be defined in advance. An empty approver set should also not result in automatic approval, unless the product explicitly provides such a rule and it is explicitly selected in the configuration.

Assigning approval tasks does not equate to granting full record permissions. Limited read capabilities required to process the approval may be granted, but object, field, time period, and operation scope must be restricted. Temporary access should also be revoked upon withdrawal or completion.

## 4. Concurrent approvals must remain within the transaction boundary

When two approvers both pass the final co-signature node, each may believe that they should proceed to the next node. The instance can be locked, or `revision` can be used for conditional updates so that a single state advance is committed only once. Conflicting parties should re-read the state instead of blindly retrying the original advance logic.

```text
begin transaction
  按租户读取并锁定实例，校验状态、轮次与操作者
  按 command_id 检查是否已处理；重复时返回原结果
  写入审批决策，更新审批任务
  汇总当前轮次决策，按定义推进实例
  必要时更新同库业务状态
  写入 workflow_event 和 outbox 事件
  保存 command_id 对应的处理结果
commit
```

The idempotency key here requires a unique constraint within the tenant and command scope, and must be bound to the request content to prevent the same key from being reused for different decisions. The uniqueness of approval events should also be guaranteed by the database.

If the business state and processes reside in different databases, one should not assume that a single local transaction can commit all of them. The process may be placed in "Business Confirmation in Progress"; the business side can be updated via retryable commands, and completion is only marked after confirmation; on failure, it enters a clear exception state or compensation path.

## 5. Why Do External Actions Repeat?

Send a message, invoke the payment or notification system after approval is granted. If submission precedes sending, a crash midway may result in missed messages; if sending precedes submission, external execution may have already occurred while local operations roll back.

A common approach is to write the events to be sent along with business updates into the same database transaction, and then have the dispatcher send them. This is the idea behind [Transactional Outbox](https://microservices.io/patterns/data/transactional-outbox.html). The dispatcher may still resend, so consumers must support idempotency; one cannot rely on this to guarantee that any external action occurs only once.

For example, when calling the expense reimbursement system, use a stable business operation ID. If the counterpart supports an idempotency key, duplicate requests will return the same result; if not, you need to first query and confirm or arrange manual verification, and you must not infinitely retry the deduction after a timeout.

The same applies to timers. The expiration scan merely indicates "it should be attempted to execute"; actual processing still requires checking the instance status and round. The workflow has been withdrawn, and late timeout events should be identified as stale events.

## 6. The process must be operable and resolvable

Running processes require viewing the current node, reason for waiting, number of retries, and the last error. Administrator interventions should also invoke formal commands, documenting the reason and pre- and post-states, to avoid directly modifying the database and bypassing events and permissions.

Historical events can help reconstruct decisions, but "replay" should not trigger external payments or notifications that have already occurred. State reconstruction for diagnostics and re-execution in production should be designed as distinct operations.

When the types of workflows are limited and semantics are stable, a custom-built lightweight implementation tends to align well with the business; when high levels of parallelism, persistent waiting, and complex operations and maintenance capabilities are required, mature engines can be evaluated. The selection process should validate fault recovery, version migration, and personnel tasks, rather than merely assessing whether workflow diagrams can be drawn.

The reliability of the process is reflected in the fact that every intermediate state is explained: why it is waiting, which actions have been completed, and where to resume after a failure. Clear state boundaries are typically more valuable than allowing more node types.

---

[Series Overview](ea-index.md) · Previous: [Abstraction of Identity](ea-identity.md) · Next: [Security and Auditing](ea-security-audit.md)
