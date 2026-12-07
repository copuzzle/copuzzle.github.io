---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-model-relations'
tags: ["EA"]
---

# Business Relationships | Designing Relationships Between Custom Objects

We previously discussed [EAV](ea-model-design-eav.md) and [wide table](ea-model-wide-table.md), which address what attributes a customer can define and how these attributes are stored. However, once real business work begins, an object rarely exists in isolation. Tasks belong to projects, projects serve customers, and there are also dependencies between tasks.

We can place the project ID in a custom field of a task. The question is: what happens after the project is deleted? Can this field point to a project belonging to another tenant? Can the same task belong to two projects simultaneously? Storing a reference is just the beginning; the relationship also encompasses constraints, lifecycle, and query behavior.

The following uses a project management SaaS with customizable objects as an example. Both the table structure and the accompanying illustrations are design examples and do not represent the internal implementation of any specific product.

## 1. First, clarify what the relationship represents

"Task belongs to project" and "Task depends on task" both appear to be connections between two IDs, but the former expresses ownership, while the latter expresses execution order. Ownership may affect permissions, and dependencies may require acyclicity; their behaviors upon deletion also differ.

| Relationship | Business Meaning | Rules That Need to Be Clarified |
| --- | --- | --- |
| Project—Task | Assignment, one-to-many | Whether a task must belong to a project |
| Task—Member | Assignment, many-to-many | Whether multiple people are allowed to own a task, and how to handle duplicate additions |
| Task—Task | Directed dependency | Whether cycles are allowed, and what notification to provide upon deletion |
| Project—Customer | Business association | Whether references to historical projects are retained after a customer is deactivated |

Therefore, before defining a relationship, one should first determine the cardinality, direction, existence, and deletion behavior. Just because the same underlying relationship table is used, the higher-level behaviors should not be made identical.

[![Relationships define constraint values; tasks are connected to projects via ownership relationships and to other tasks via dependency relationships.](media/ea-relations.svg)](media/ea-relations.svg)

## 2. Fixed Fields, Intermediate Table, or Generic Relationship Table

The fixed core ownership can be directly stored as `task.project_id`. If it is required each time a task is queried, placing it in the core table is usually the most straightforward approach. The relationship between tasks and owners is many-to-many, and an intermediate table `task_assignee` can be used. For customer-defined "associated purchase orders," it is appropriate to delegate them to a generic relationship structure.

| Solution | Advantages | Costs and Limitations |
| --- | --- | --- |
| Physical reference fields | Direct queries, easy to set foreign keys | New relationships may require schema modification; not suitable for arbitrary many-to-many |
| Business-specific intermediate table | Clear constraints, can carry attributes such as assignment time | As the number of relationship types increases, more tables and access code are required |
| Generic relationship table | Relationships can be dynamically added; access logic can be reused | Type, cardinality, and business constraints require additional implementation |

The three approaches can coexist. Flexible foundational capabilities should allow businesses to choose appropriate structures, rather than requiring all relationships to be expressed through generic tables.

For the dynamic part, the following logical structure can be designed first:

```text
relation_definition(
  tenant_id, id, source_object_id, target_object_id,
  cardinality, required, delete_policy, version
)
relation_value(
  tenant_id, relation_id,
  source_record_id, target_record_id, created_by, created_at
)
```

`relation_id` determines which object types are allowed at each end. For example, in “a task belongs to a project,” the source object must be a task and the target object must be a project. When writing a relationship value, both endpoint records and the relationship definition must belong to the same tenant. Checking that both IDs exist is insufficient.

The deduplication constraint can be `(tenant_id, relation_id, source_record_id, target_record_id)`. For at most one target relationship per source record, source-side uniqueness is also required. Since the same universal table may contain multiple cardinalities, this constraint cannot be applied to the entire table indiscriminately; the table can be split by relationship type, or an additional single-value reference structure can be designed. Relying solely on the application performing a lookup followed by insertion cannot resolve concurrent duplicates.

If all dynamic records share a unified catalog, a tenant-aware composite foreign key can be used to verify reference existence; if records are scattered across different physical tables, a regular foreign key cannot dynamically select the target table. For database semantics of composite foreign keys, uniqueness, and delete actions, see the [PostgreSQL Constraints Documentation](https://www.postgresql.org/docs/current/ddl-constraints.html).

## 3. What Is Most Difficult to Maintain Is the Lifecycle of Relationships

Someone is adding tasks to a project, while another request simultaneously deletes the project. Both requests have passed their respective "checks," yet dangling relationships may still occur. It is necessary to place existence validation and writes under transactional protection that ensures consistency, for example by locking the target record, and to require that the deletion path adhere to the same locking protocol; when foreign keys are available, the database should perform the final check.

| Scenario | Example Selection | Additional Actions Required |
| --- | --- | --- |
| Project still has valid tasks | Delete restriction | Notify of remaining tasks, provide migration entry point |
| Remove optional customer association | Resolve reference | Log original association to prevent silent loss of history |
| Delete data that is fully attached to the master record | Cascading processing | Clearly define scope to avoid propagation to independent objects |
| Archive project | Retain relationships | Handle hiding in normal queries and retention in historical queries separately |

Soft deletion also requires these rules. When restoring tasks, the original project may have already been permanently deleted; rechecking is still necessary before restoring associations. Batch imports must adhere to the same set of constraints and cannot bypass validation just because they are backend operations.

Dependency relationships also present additional issues: when adding A→B, if B can already reach A, a cycle will be formed. Reachability checks can be performed on the subgraph during write operations. However, if two concurrent requests add A→B and B→A respectively, both individual checks may pass. Therefore, it is necessary to establish serialized modification boundaries for the same dependency graph, such as project-level locks, or a transactional scheme capable of detecting conflicts and retrying.

## 4. Relationships Must Be Queryable Effectively

A common requirement is "querying uncompleted tasks across all projects under customer A." In implementation, the condition needs to be expressed as objects and relationships, followed by query generation, rather than loading all relationships into memory for traversal.

Below is a sample query on the fixed business table; parameters should be validated and bound by the server:

```sql
SELECT t.id, t.title
FROM task t
WHERE t.tenant_id = :tenant_id
  AND t.status = 'open'
  AND EXISTS (
    SELECT 1 FROM project p
    WHERE p.tenant_id = t.tenant_id
      AND p.id = t.project_id
      AND p.customer_id = :customer_id
  );
```

The actual query also needs to inject record permission conditions. This only demonstrates the association method and cannot be directly treated as a complete data access interface.

The general relationship table should at least consider forward and reverse access, such as indexes starting with `(tenant_id, relation_id, source_record_id)` and `(tenant_id, relation_id, target_record_id)`. When the list displays associated names, targets can be loaded in batches by object type to avoid one hundred queries resulting from one hundred tasks. For associated targets that the user is not authorized to view, they should be hidden or masked according to the authorization results; data must not be leaked via associated names.

The depth of associations also needs to be limited. Allowing users to arbitrarily nest "associations of associated objects" will make query costs difficult to estimate. The first version can support only a limited depth, with complex analyses handled through dedicated report models.

## 5. Aggregation fields introduce consistency selection

The "Number of Uncompleted Tasks" on a project is a relational derived value. Real-time aggregation is easy to interpret, but wide tables can be expensive; asynchronous maintenance reads quickly, yet introduces latency. Displaying counts can tolerate brief latency, whereas deciding whether to allow deletion of a project should involve reading authoritative data or validating within a protected transaction.

Asynchronous maintenance must handle duplicates and out-of-order entries while preserving reconstruction capability. Incrementing only upon receiving new events and decrementing upon deleting events makes it easy to miscalculate when retries occur. Event deduplication and version checking can be employed, along with periodic reconciliation against authoritative records for correction.

If a certain relationship gradually becomes the core path, it can be migrated to a dedicated structure: first identify the single write source, then backfill, catch up on increments, compare results, and switch reads. Do not allow both structures to support independent writes for an extended period of time.

The relationship layer sits atop attribute storage and also provides the foundation for subsequent [permissions policies](ea-permission-abac.md), [identity](ea-identity.md), and [form views](ea-forms-views.md). Its value lies in ensuring that the same business relationship, whether established via a page, an API, or import, adheres to identical constraints.

---

[Series Overview](ea-index.md) · Previous: [Data Model: Wide Table](ea-model-wide-table.md) · Next: [Permissions Framework: ABAC](ea-permission-abac.md)
