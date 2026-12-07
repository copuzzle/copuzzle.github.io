---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-data-access'
tags: ["EA"]
---

# Data Access with Sharing Rules | Making Record Sharing Queryable

In [ABAC](ea-permission-abac.md), we abstract access conditions into policies. However, when an administrator requests "sharing projects in the East China region with the delivery team," if each query traverses rules, matches records, and expands organizational members, the computational cost will increase rapidly.

Another approach is to precompute some sharing relationships in advance when rules or data change. During query time, these results are read to answer who has what capabilities over which record. Part of the authorization problem has been transformed into a data maintenance problem.

The Salesforce public documentation illustrates how shared tables and group maintenance data participate in access calculations. This article first explains the public mechanism, then presents its own simplified approach; the two do not represent the same implementation.

## 1. Sharing as a Layer of Record Access

Salesforce distinguishes between object and field access and record access: the former determines which objects can be operated on and which fields can be viewed; the latter determines which records can be accessed. Organization default access provides a baseline, while mechanisms such as role hierarchies, sharing rules, teams, and manual sharing further open access. Object-level capabilities such as View All and Modify All also carry special semantics. [Official Record Access Documentation](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-intro.html)

Therefore, "sharing with the delivery team" cannot be interpreted as "bypassing all checks." One's own system may first check tenant boundaries, entity status, and object capabilities, then compute record access, and finally apply field and other mandatory restrictions.

Sharing rules are used to expand record access; there are also separate mechanisms such as restriction rules for access limitation, and these cannot be conflated into a single type of rule. There are also product boundaries regarding role hierarchy and the inheritance behavior of specific objects, which cannot be directly equated with a department tree. [Platform Sharing Architecture](https://architect.salesforce.com/docs/architect/fundamentals/guide/platform-sharing-architecture.html)

The version and quantity limits from the old draft are not adopted here; they do not affect the design derivation and may also change with the product.

## 2. From Public Mechanism to Simplified Model

The shared row in Salesforce documentation contains records, users or groups, access levels, and sharing reasons. Record queries combine object records, shared data, and group maintenance data. Sharing with groups and maintaining members separately can reduce the need to replicate the shared row for each user. [Shared Row Description](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-entity.html), [Access Calculation Description](https://developer.salesforce.com/docs/platform/salesforce-record-access-under-the-hood/guide/uth-arch.html)

The following figures and tables are design examples for this document and do not describe Salesforce's current physical implementation.

[![Generate shared entries with sources, and users obtain access through group membership; when a source is revoked, retain the other sources.](media/ea-sharing.svg)](media/ea-sharing.svg)

```text
access_group(tenant_id, group_id, name)
group_member(tenant_id, group_id, member_id)
record_share(
  tenant_id, object_id, record_id,
  grantee_type, grantee_id, access_level,
  source_type, source_id, source_version
)
```

The first version may only support direct users and non-nested groups. Group nesting increases the costs of cycle detection, propagation relationship maintenance, and updates. All unique constraints and join queries must include the correct tenant scope.

## 3. Why Must Shared Sources Be Preserved

Assume that task T1 has two authorizations for the delivery group: a regional rule grants read-only access, and an administrator manually grants edit access. After deleting the regional rule, the delivery group should still retain edit permissions.

| Record | Subject | Capability | Source |
| --- | --- | --- | --- |
| T1 | Delivery Group | read | rule:region-east |
| T1 | Delivery Group | edit | manual:share-17 |

If only the final result "Delivery Group can edit T1" is retained, it will be difficult to know what to delete when revoking permissions. Source details should be retained, and revocation should be performed per source; effective access results should then be merged at runtime or summarized separately. The summary must be reconstructible from the details.

In models that contain only `read < edit` and include read operations, the maximum level can be taken. After adding capabilities such as deletion, owner transfer, and re-sharing, they do not necessarily exhibit a linear size relationship; explicit capability sets are more appropriate, and it is not feasible to encode all of them into numbers and then take the maximum value.

## 4. How Shared Data Forms the Query Scope

The following snippet only shows the record read scope; member, object, and field permissions still need to be checked at the outer layer:

```sql
SELECT r.id, r.title
FROM task r
WHERE r.tenant_id = :tenant_id
  AND r.is_deleted = false
  AND (
    r.owner_member_id = :member_id
    OR EXISTS (
      SELECT 1 FROM record_share s
      WHERE s.tenant_id = r.tenant_id
        AND s.object_id = :task_object_id
        AND s.record_id = r.id
        AND s.access_level IN ('read', 'edit')
        AND (
          (s.grantee_type = 'member' AND s.grantee_id = :member_id)
          OR (s.grantee_type = 'group' AND EXISTS (
            SELECT 1 FROM group_member gm
            WHERE gm.tenant_id = s.tenant_id
              AND gm.group_id = s.grantee_id
              AND gm.member_id = :member_id
          ))
        )
    )
  )
ORDER BY r.id
LIMIT :page_size;
```

`member_id` and `tenant_id` come from a validated context. This teaching example does not yet include rule version changes or explicit deny conditions; a production implementation must incorporate the revocation approach described below.

Using `EXISTS` can prevent task duplication caused by multiple authorization sources, which helps maintain pagination semantics. The index needs to separately consider finding records from subjects, checking access from records, and finding groups from members. When the cost of `OR` involving owners and sharing conditions is too high, the execution plan of comparing branch queries followed by deduplication can be considered.

Real-time computation is suitable for systems with few rules and limited scale; materialized sharing is suitable for scenarios with high read loads and relatively stable rules; the hybrid approach precomputes structural access, while leaving session conditions and sensitive actions to immediate policies.

## 5. Changes and recalculation are the real challenges

When a member joins a group, if the current group relationship is queried and read, shared rows may not need to be modified; if expanded to users in advance, batch modification is required. Changes to rule conditions, record attributes, and owners may affect the shared entries themselves. Optimizing reads typically increases the responsibility for change maintenance.

Rule deployment can follow the sequence: "compute new version → validate → switch to effective version → retire old version." Consumers must validate the version; they must not allow old tasks to continue issuing valid authorizations after the switch. Unique source keys, event deduplication, and deterministic recalculation results ensure that failed retries do not result in duplicate authorizations.

Adding authorization later primarily impacts availability, while revoking permissions later may lead to data leakage. Therefore, when immediate permission revocation is required, the authoritative rejection boundary or authorization version should first be synchronized and updated so that the execution point rejects stale results, followed by asynchronous cleanup of the shared table. Simply adding a version field and continuing unconditional lookups of old rows provides no protection. When versions do not match, the request should be rejected or routed back to authoritative computation; it must not be silently allowed through.

Recalculation also requires batching, rate limiting, progress tracking, and failure recovery. Shared data is derived output, and tools should be available for source-based reconciliation and reconstruction from authoritative rules.

## 6. When Is It Worth Introducing Shared Tables

The data volume depends on the number of records, the number of entities per record, the number of sources, and whether group members are expanded. A large group does not necessarily generate many shared rows, but when many independent users or rules share the same set of records, it can still lead to bloat.

Before deployment, representative-scale comparisons, recalculation, revocation of permissions, and storage costs should be used. For simple internal systems, ordinary join conditions may already suffice; configurable SaaS requires more unified shared semantics, as well as the ability to explain "where permissions come from."

Material references from the original draft: [Salesforce Multi-Tenant Architecture](https://architect.salesforce.com/fundamentals/platform-multitenant-architecture), [Historical Architecture Presentation](https://www.slideshare.net/slideshow/understanding-the-salesforce-architecture-how-we-do-the-magic-we-do/53849712), [Database Introduction](https://noltic.com/stories/what-is-salesforce-database), [Sharing Rules Introduction](https://www.reco.ai/hub/sharing-rules-in-salesforce), [Architecture Foundations](https://architect.salesforce.com/fundamentals/architecture-basics). These are retained for further reading; the mechanisms described in this article are based on the above official documentation access materials, and do not conclude with third-party limitations or Oracle implementation speculations.

---

[Series Overview](ea-index.md) · Previous: [ABAC in the Permissions Framework](ea-permission-abac.md) · Next: [Abstraction of Identity](ea-identity.md)
