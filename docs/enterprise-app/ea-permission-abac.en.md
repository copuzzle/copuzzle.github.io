---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-permission-abac'
tags: ["EA"]
---

# ABAC Permissions | Making Access Decisions Explainable

Permissions for enterprise applications often start with several roles: administrator, project manager, and regular member. Next, the customer requires that managers can only manage the projects they are responsible for, external members can only modify tasks they created, and editing cannot continue after a project is archived.

These requirements depend not only on roles, but also on resource ownership and current state. Continuing to add roles will result in an increasing number of roles, and it will still be difficult to express the actual conditions.

ABAC, namely Attribute-Based Access Control, takes the subject, resource, action, and necessary environmental attributes as policy inputs. This is the fundamental approach described in [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final). The following discusses how to implement this in project management SaaS; example policies and compositional semantics are design choices of this paper.

## 1. How many different issues are included in a single access?

"Ability to modify tasks" may be broken down into four layers: whether the edit functionality is available, whether there are permissions to edit task objects, whether this specific task can be edited, and whether the budget field can be modified.

Controlling only buttons does not resolve API access; recording visibility does not imply that all fields are visible. Implementation can be layered, but callers should preferably use a unified entry point to avoid manually assembling permissions for each individual interface.

The subject uses its membership within the current tenant. First, understand `member_id` as "a membership identifier for a certain account in a certain tenant"; see [Abstraction of Identity](ea-identity.md) for the complete model. Having only global accounts without an organizational context can easily lead to bringing the capabilities of one tenant into another tenant.

## 2. Write business requirements as policies

Taking "Project members can only modify unarchived tasks of this project" as an example, the following is a pseudocode DSL for the restricted policy structure, which does not correspond to the existing syntax of any specific engine:

```yaml
id: project-member-edit-task
version: 3
target:
  resource_type: task
  action: update
effect: allow
condition:
  all:
    - subject.membership_status == active
    - subject.tenant_id == resource.tenant_id
    - is_project_member(subject.member_id, resource.project_id)
    - resource.archived == false
    - resource.project_archived == false
```

Roles can become attributes within `subject.roles`, and relationships can also become inputs. What is added is the capability to express conditions, as well as the boundaries for centralized management of conditions.

When multiple policies take effect simultaneously, composite rules are also required. This document adopts the following approach: access is permitted only if all system-enforced constraints are satisfied, there exists a matching allow policy, and there is no matching deny policy; if evaluation is not possible, the request is treated as denied. This is not the only option for ABAC, but rule authors and execution code must use the same semantics.

Tenant isolation, member deactivation, and object-level capabilities can be incorporated into system-enforced constraints and cannot be overridden by regular tenant policies. Attributes originate from trusted server-side data; `is_admin=true` provided by the client cannot serve as a basis for authorization.

[![ABAC execution chain: attributes and policies participate in decision-making, with the execution layer performing individual checks and list-range filtering respectively.](media/ea-abac.svg)](media/ea-abac.svg)

## 3. Responsibilities for Decision-Making and Execution

Policy management is responsible for versioning and deployment, the attribute layer reads member and resource states, the decision layer performs evaluation, and execution points are implemented through queries, modifications, and exports. The first version can entirely be implemented in a monolithic application, without requiring independent services to be deployed for each responsibility.

Two logical interfaces can be stabilized first:

```text
authorize(context, action, resource, changed_fields)
  -> allow / deny + reason_code + policy_version

compile_scope(context, action, object_type)
  -> query_predicate + readable_fields + policy_version
```

The former processes a single, explicit resource, while the latter handles "which resources can be accessed." Neither may maintain its own set of rules; otherwise, discrepancies such as the list not being visible but the details still being openable will occur.

When making modifications, also verify the changed fields. The ability to edit the title does not mean the task can be migrated to any project. For ownership fields, check the original resource and target relationships, and clearly define which conditions should use the pre-change value and which should use the candidate new value.

## 4. Converting policies into queries is the real challenge

If twenty tasks are queried first and permissions are checked for each one individually, only three tasks may remain on the page. The total count and aggregate results may also already expose data to which access is denied. For pushdownable policies, the authorization scope should be established first, followed by sorting and pagination.

```sql
SELECT t.id, t.title
FROM task t
WHERE t.tenant_id = :verified_tenant_id
  AND t.archived = false
  AND EXISTS (
    SELECT 1 FROM project_member pm
    JOIN project p
      ON p.tenant_id = pm.tenant_id AND p.id = pm.project_id
    WHERE pm.tenant_id = t.tenant_id
      AND pm.project_id = t.project_id
      AND pm.member_id = :verified_member_id
      AND pm.status = 'active'
      AND p.archived = false
  )
ORDER BY t.id
LIMIT :page_size;
```

This snippet only shows the resource conditions of the example policy. Object permissions, member validity, denial policies, and field selection still need to be uniformly enforced; this SQL cannot directly replace full authorization. Table names and field names originate from controlled metadata, and values are bound via parameters.

Not all conditions can be compiled into SQL. Judgments that invoke external services in real time are difficult to use for filtering collections of millions of records. Policy capabilities can be categorized into three types: those that can be directly pushed down, those that can be queried via precomputation, and those that support only single-instance decisions. Conditions that do not support set queries should have their applicable entry points restricted or controlled scanning workflows designed; they must not be silently ignored.

[Sharing Rules](ea-data-access.md) is the approach of pre-converting certain record access relationships into queryable data. It introduces issues related to maintenance and permission revocation timelines, and does not automatically eliminate complexity.

## 5. After changes, authorization must also change

After a user reads the task, the project may be archived. Even if a recheck is performed before writing, there remains a window between the check and the write. Under strong consistency requirements, the relevant checks and write operations must be placed within a protected transaction, or updates must be made via version conditions, with the state change path participating in the same concurrency protocol.

Permission caching may require the policy version, member authorization version, and resource version. A short TTL can only limit stale data; it does not imply immediate revocation of permissions. For termination or bans, members can first be synchronized to a disabled state or their authorization version can be upgraded, followed by cleanup of derived data. The execution point must actually verify the versions for the version numbers to be meaningful.

For long-duration exports, permissions should be validated at the start and upon delivery of the results. Whether continuous checks are performed during execution must be clearly defined according to business requirements; a single authorization at submission cannot constitute permanent permission.

## 6. Policies should be explainable and testable

Administrators need to answer "Why can't this person see this task?". They may retain the reason code, hit policy version, and authorization source, then display them through a controlled diagnostic interface. Denial messages for regular users should not disclose sensitive object attributes.

Before policy deployment, simulate new authorization, revocation of authorization, and evaluation failure using representative principals and resources. Regression coverage should include at least cross-tenant scenarios, member deactivation, project archiving, field-level denial, as well as consistency for single records, lists, counts, and exports.

Business validation boundaries should also be preserved. "Whether a task can be modified" falls under authorization, while "the project duration cannot be negative" falls under data constraints. Stuffing all rules into the permissions engine will obscure error semantics and will also make query compilation increasingly difficult.

---

[Series Overview](ea-index.md) · Previous: [Business Relationships](ea-model-relations.md) · Next: [Sharing Rules](ea-data-access.md)
