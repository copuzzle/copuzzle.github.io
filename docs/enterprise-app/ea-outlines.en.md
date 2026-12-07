---
slug: 'ea-outlines'
tags: ["EA"]
---

# Enterprise Application Engineering | Reviewed Outlines for Upcoming Articles

This outline has been reviewed and approved; the first edition of the main text will be completed accordingly on December 7, 2026. Each article can be accessed via the [Series Overview](ea-index.md); the following section retains the articles, discussion boundaries, and chapter layout for this round of writing.

## Writing Scope and Cohesion

- Existing content: "Data Model - EAV" and "Data Model - Wide Table". Going forward, the writing structure of "Business Problem → Abstraction and Data Structure → Implementation and Trade-offs → Evolution" will be continued; both attribute storage approaches will not be reintroduced.
- Existing draft: "Data Access - Sharing Rules". Retain the materials from `ea-data-access.md` and continue writing according to the outline below; existing links, product limitations, and implementation descriptions will be verified item by item while drafting the main text.
- "Model Design" `ea-model-design.md` currently contains only terminology and reference links; it will serve as material for existing model articles and will not be expanded into a separate duplicate article.
- Cross-cutting case: a project management SaaS supporting multiple tenants and allowing custom objects and fields. Projects, tasks, members, customers, and approval forms will be used to link the various articles; the example structure is intended to illustrate design and does not represent the internal implementation of any existing product.
- Each article addresses one primary question, while also outlining applicable conditions, trade-offs, and failure scenarios. Tenant boundaries run through all articles; the permissions article is responsible for explaining authorization, and the security article is responsible for explaining protection and traceability.
- No independent topics outside the overall outline will be added. Metadata versions, caching, async tasks, and deployment differences will be discussed in the relevant sections.

## 1. Business Relationships | Objects can be customized; how should relationships be designed?

Draft Document: `ea-model-relations.md`

**Core Issue**: When both objects and fields are defined by the customer, how can references, constraints, and queries between objects remain reliable?

### 1.1 Moving from Attribute Storage to Relational Modeling
- Building on EAV and wide tables: Storing the next ID does not equate to clearly expressing business relationships.
- Distinguishing association, containment, dependency, and membership relationships; what is the difference between task assignment to a project and the dependency between tasks?

### 1.2 Relationship Metadata and Data Structure
- One-to-many, many-to-many, self-association; relationship direction, cardinality, mandatory and unique constraints.
- Applicability conditions and trade-offs for reference fields, intermediate tables, and generic relationship tables.
- Example: `relation_definition`, `relation_value`, and fixed business relationship tables; how tenants and object types enter constraints.

### 1.3 Relationship Integrity and Lifecycle
- What can foreign keys guarantee, and which constraints in dynamic objects need to be enforced at the application layer.
- Restrictions during deletion, disassociation and cascading; soft deletion, recovery, and bulk import.
- Handling of concurrent writes, duplicate associations, circular dependencies, and cross-tenant references.

### 1.4 Relationship Queries and Derived Calculations
- Join filtering, reverse queries, join counts, and aggregate fields.
- Indexes, bulk loading, and query depth limits; avoiding row-by-row queries.
- Boundaries between synchronous computation and asynchronous derivation, and how results are updated after relationship changes.

### 1.5 From Generic to Dedicated Business Structure
- Under what circumstances should generic relationships be retained, and under what circumstances should high-frequency business logic be modeled independently?
- Validate the design using project—task—dependency relationships, and list migration costs and scenarios where it is not applicable.

**Proposed Matching Examples**: relational metadata table, comparison of three storage solutions, deletion behavior matrix.

## 2. ABAC in the Permissions Framework｜Turning Access Decision-Making into Explainable Policies

Draft Document: `ea-permission-abac.md`

**Core Issue**: When roles are insufficient to capture customer differences, how should personnel, resource, and environment attributes be combined while controlling authorization complexity?

### 2.1 First, distinguish several types of access issues
- What each of functional permissions, object permissions, field permissions, and record permissions address.
- Illustrate the limitations of pure role-based determination using the example: "Project members can only modify tasks in this project that have not been archived."

### 2.2 Evolution from RBAC to Attribute-Based Policies
- Four types of inputs: principals, resources, actions, and environments; roles participate in the evaluation as principal attributes.
- Policy structure: applicable targets, conditions, and effects; how default denial and policy conflicts are handled.
- Tenant isolation serves as a mandatory system boundary and cannot be relaxed by ordinary business policies.

### 2.3 Boundaries of Policy Execution
- Responsibilities of policy management, attribute retrieval, policy decision-making, and execution points.
- How lists, single-item reads, modifications, exports, and background tasks use the same authorization semantics.
- Field read/write control, batch operations, and prevention of data leakage caused by querying first and then filtering.

### 2.4 From Rule Evaluation to Database Query
- Which conditions can be compiled into query predicates, which require precomputation, and which cannot be directly pushed down.
- Consistency between single decision and list queries; permission semantics for pagination, counting, and aggregation.
- Permission caching, attribute change, and expiration mechanisms; trade-offs between performance and revocation latency.

### 2.5 How Policies Are Maintained and Interpreted
- Policy versions, simulation evaluations, change previews, and authorization rationale.
- Positive and negative examples, cross-tenant use cases, permission change regressions, and handling on failure.
- Why not cram all business validations into the permissions engine.

**Sample Configuration**: a complete policy, an authorized call chain, and illustrative examples of single and list executions under the same policy.

## 3. Data Access - Sharing Rules｜Transforming Record Sharing into Queryable Data

Continue writing file: `ea-data-access.md`

**Core Issue**: Faced with a large volume of records and complex organizational relationships, how can shared results be organized in advance so that "who can view which records" can be queried efficiently?

### 3.1 From Instant Judgment to Shared Data
- Addressing the query challenge of ABAC: the cost of traversing all rules for each access.
- Distinguishing access policies, shared authorization sources, and effective access results.

### 3.2 Design Approach for Salesforce Record Access
- Hierarchical relationship between object and field permissions and record sharing.
- Roles of organization default access, record owner, role hierarchy, sharing rules, and manual sharing.
- Which mechanisms expand record access; avoiding the misstatement that sharing is an entry point for bypassing object permissions.
- Based on official documentation, distinguishing public mechanisms, conceptual examples, and undisclosed internal implementations.

### 3.3 Designing Your Own Shared Data Model
- Relationships between users, groups, group members, records, and shared entries.
- Example: records, authorized entities, access levels, authorization sources, and source identifiers.
- How multiple authorization sources are merged; why revoking a source does not directly delete all accesses.

### 3.4 How Shared Data Participates in Queries
- How users and their groups are associated with shared entries.
- Design of combinations, deduplication, pagination, and indexing for owner access versus shared access.
- Cost comparison of on-demand computation, materialized sharing, and hybrid approaches.

### 3.5 Changes and Recalculations Are the Real Challenges
- Handling when the owner, organizational structure, group members, rules, and record attributes change.
- Incremental maintenance, batch recalculations, idempotency, failure retries, and reconstruction.
- How to handle authorization delay and revocation delay separately, to prevent stale shared results from continuing to be released.

### 3.6 When to Adopt Shared Tables
- Document the amplification effects arising from record scale, group scale, sharing density, and change frequency.
- The combined boundaries with ABAC, as well as distinct choices between internal systems and general-purpose SaaS.

**Proposed Matching Examples**: Shared Data ER Diagram, Multi-Source Permission Revocation Example, Rule Recalculation Sequence Diagram. Product versions and quotas will only be referenced after verification in the main text.

## 4. Identity Abstraction | Why Should Accounts, Individuals, and Organizational Members Be Separated

Draft Document: `ea-identity.md`

**Core Issue**: How does the system maintain consistency in identity, business affiliation, and historical records when an individual joins multiple organizations, uses different login methods, or leaves?

### 4.1 Why a single user table gradually becomes insufficient
- Differences between login accounts, individual profiles, tenant members, departmental roles, and business entities.
- Scenarios where the same account joins multiple tenants, external collaborators, and service accounts.

### 4.2 Identity Model and Stable Identifiers
- `account`, `external_identity`, `tenant_member`, and responsibilities related to organizational relationships.
- Why email addresses, phone numbers, and external identity identifiers are unsuitable as primary keys for all business entities.
- Which layer of identity each of the data creator, owner, and approver references.

### 4.3 How Authentication Results Enter the Tenant Context
- Integration boundaries between local login and enterprise identity providers.
- The relationship among successful login, organizational membership, and business authorization.
- Organization switching, tenant binding within a session, and multi-device session expiration.

### 4.4 Member Lifecycle
- Invitation, joining, deactivation, exit, and rejoining; differences between account deactivation and member deactivation.
- Task handover upon departure, approval proxying, historical signing, and audit retention.
- External directory synchronization, duplicate identity merging, and conflict resolution.

### 4.5 Providing Stable Inputs for Permissions and Processes
- Boundaries between organizational relationships and business roles, avoiding direct equating of departments with permissions.
- How identity change events drive permission revocation, shared recalculation, and process handling.
- In SaaS versus customer-independent deployments, which identity capabilities need to be replaceable.

**Proposed Matching Examples**: Identity relationship diagram, one person multiple organizations example, offboarding processing sequence diagram.

## 5. Approval and Workflow | From Status Fields to Evolvable Business Execution

Draft Document: `ea-workflow.md`

**Core Issue**: When customers require different approval rules, how can the workflow be made configurable while ensuring reliable execution of business operations?

### 5.1 When Process Capabilities Are Required
- Scope of capabilities for state machines, approval workflows, and general workflows.
- Define the scope of support for the first phase, starting from task completion approvals and expense approvals.

### 5.2 Separation of Definition and Instance
- Process definition, version, node, routing condition, instance, task, and event record.
- How to handle field type and metadata changes when conditions reference custom fields.
- Which version a run instance is bound to, and whether definition changes affect in-transit processes.

### 5.3 Approval Semantics and Person Resolution
- The semantics of sequence, countersignature, parallel signature, rejection, withdrawal, forwarding, and delegation.
- Determining approvers based on identity and organizational relationships; what to do when no one can approve or when an approver leaves the organization.
- The relationship between approval task allocation and access permissions to business records.

### 5.4 Concurrency and Reliable Execution
- Duplicate submissions, concurrent approvals, timeouts, and scheduled tasks.
- Consistency of state transitions, business updates, and event emissions; idempotency, transactional messages, and compensation.
- External callbacks and failure retries; which actions cannot be guaranteed to execute only once.

### 5.5 Maintainable Process System
- Administrator intervention, stuck instance troubleshooting, historical replay, and operation auditing.
- Rationale for developing a lightweight state machine in-house versus introducing a process engine.

**Proposed Matching Examples**: Approval status diagram, definition and instance models, duplicate callback handling example.

## 6. Security and Auditing | From Preventing Privilege Escalation to Answering What Happened

Draft Document: `ea-security-audit.md`

**Core Issue**: Beyond permission determination, how do enterprise applications safeguard tenant and data boundaries, and provide trustworthy operation traceability?

### 6.1 Determining Boundaries from Business Assets and Entry Points
- Business records, attachments, vouchers, and export files; web pages, open APIs, backend tasks, and Ops entry points.
- Distinguishing authentication, authorization, protection, and auditing, building upon the previous articles on identity and permissions.

### 6.2 Implement isolation at each data path
- Tenant context in databases, caches, search systems, object storage, and asynchronous messaging.
- Inspection points for out-of-bounds object ID access, batch APIs, download links, and export tasks.
- Permissions and audit trails for Ops administrators, integration accounts, and proxy user operations.

### 6.3 What Should Audit Records Include
- Subject, tenant, action, target, result, time, source, and associated request.
- Differences between business change history, security events, and diagnostic logs.
- Masking of sensitive fields, values before and after changes, and access control for the logs themselves.

### 6.4 Reliability of Audit Records
- Handling strategy for business success but audit write failure.
- Trade-offs between synchronous database persistence, transactional events, and independent storage; issues with duplicate events and ordering.
- Constraints among retention, archiving, tamper-proofing, and deletion requirements; do not equate ordinary logs with trusted credentials.

### 6.5 From Audit Records to Actual Investigation
- Chain together a permissions change, data export, and backend download.
- Detection of anomalous access, tenant querying, and evidence export; responsibility boundaries under different deployment patterns.

**Proposed Matching Example**: Tenant data flow diagram, audit event structure, a single-exported audit chain.

## 7. Forms and Views | Turning Metadata into Usable Business Interfaces

Draft Document: `ea-forms-views.md`

**Core Issue**: How can the same set of custom objects support the data entry and viewing requirements of different roles, use cases, and customers?

### 7.1 The data model cannot be directly equated with the interface
- What field definitions, form layouts, and view configurations manage separately.
- An example of a task object corresponding to a creation form, detail page, list, and dashboard.

### 7.2 Form Configuration Model
- Grouping, ordering, controls, default values, interdependencies, display conditions, and validation rules.
- Type validation and business constraints are handled by the server; hidden fields do not equate to access prohibition.
- Stable identifiers for layout-referenced fields, as well as configuration checks after field deletion.

### 7.3 Views and Unified Query Expressions
- Filter condition tree, sorting, column configuration, grouping, and aggregation.
- Personal views, shared views, and system views; saving configurations does not imply saving data permissions.
- How query expressions combine field metadata and authorization conditions to restrict high-cost queries.

### 7.4 Compatibility After Metadata Changes
- Field renaming, type changes, option deactivation, and configuration versions.
- Draft, release, preview, and rollback; how old clients and cache handle these.
- Execution constraints for formulas and expressions to prevent arbitrary code execution.

### 7.5 From Generic Interface to Business-Specific Interface
- Responsibilities of the generic renderer, extension components, and dedicated pages.
- Customer-customized reuse boundaries, as well as governance of configuration complexity.

**Proposed Configuration Example**: object—form—view relationship diagram, a form configuration and filter conditions tree.

## 8. Localization Languages | System Design Beyond Translation Text

Draft Document: `ea-i18n-language.md`

**Core Issue**: How can system interfaces, customer-customized content, and user-generated content each support multiple languages?

### 8.1 First, determine which content requires localization
- System copy, object and field labels, enumeration options, and differences in business content.
- Define the scope based on how the same project appears in user interfaces for different languages.

### 8.2 Stable Identifiers and Translation Resources
- Separate copy keys, field IDs, enumeration codes, and display labels.
- Default language, tenant language, user language, and resource fallback chain.
- Lifecycle of rename, missing translation, and customer-defined translations.

### 8.3 Localization of Sentences and Formatting
- Placeholders, plurals, word order, number, and currency formatting; avoid string concatenation.
- Which layer is responsible for date display formatting and which for time zone conversion?
- Language differences in sorting, search, and tokenization should not be assumed to be resolved by simply changing labels.

### 8.4 How Language Context Is Passed Across Services
- Pages, API errors, emails, notifications, reports, and exports.
- Which language backend tasks use when there is no current session.
- Separation of machine-readable error codes from user-facing copy.

### 8.5 Translation Delivery and Quality Assurance
- Resource extraction, version management, missing detection, pseudo-localization, and layout checking.
- Resource coverage for independently deployed customers and upgrade compatibility.

**Proposed Matching Examples**: multilingual metadata structure, language fallback chain, language selection table for backend notifications.

## 9. Local Timezone for Localization | Even If Time Is Stored Correctly, Business Calculations May Still Be Incorrect

Draft Document: `ea-i18n-timezone.md`

**Core Issue**: When collaborating across regions, how can event timestamps, local dates, and recurring schedules be distinguished to ensure semantic consistency in storage, presentation, and computation?

### 9.1 First, define the business meaning of time
- Occurrence moment, pure date, local date and time, duration, and periodic schedule.
- Why creation time, birthday, task deadline, and weekly stand-up meetings cannot use the same model.

### 9.2 Storage Conventions and Time Zone Information
- Unified storage and display conversion of event timestamps; pure dates should not be forcibly converted into timestamps.
- Distinction between time zone identifiers and fixed offsets, and when the original time zone needs to be preserved.
- Type conventions across databases, enterprise applications, APIs, and clients.

### 9.3 Daylight Saving Time and Duplicate Schedules
- How to clearly define handling strategies for non-existent and recurring local times.
- The difference between "nine o'clock every day" and "every twenty-four hours."
- How historical records and future plans should be handled separately after timezone rules are updated.

### 9.4 Business Time Zone in Queries and Statistics
- Start and end boundaries of "today" in a specific location, as well as half-open interval queries.
- Daily statistics, monthly reports, cutoff times, and cross-regional SLAs.
- Selection and explicit display of user time zone, organization time zone, and report time zone.

### 9.5 Backend Tasks and Test Boundaries
- Scheduling, retrying, cross-day execution, and repeated triggering.
- Fixed-clock testing, covering year-end transitions, daylight saving time, non-integer-hour offsets, and pure date scenarios.

**Sample Configuration**: time type selection table, multi-location display at the same moment, and example of converting local date to query interval.

## 10. Service Monitoring | From Service Liveness to Business Normality

Draft Document: `ea-observability.md`

**Core Issue**: When slow queries, shared latency, or process stalls occur in multi-tenant, configurable enterprise applications, how can the actual business impact be detected and located?

### 10.1 Defining Observability Objectives from Business Paths
- Success rates, latency, and completion timeliness for login, task query, approval, and export.
- Distinguishing system resource health, API health, and business outcomes; allocating responsibilities by deployment model.

### 10.2 How Metrics, Logs, and Call Chains Work Together
- Service metrics and database metrics are responsible for detecting anomalies; structured logs and call chains are responsible for localization.
- Associated identifiers for requests, tasks, and process instances, as well as the propagation of tenant context.
- The distinction between business audit and diagnostic data; refer to the Security and Audit section.

### 10.3 Special Observability Requirements for Multi-Tenant Systems
- Overall health is normal but individual tenants exhibit anomalies; configuration differences, hot tenants, and resource contention.
- Avoid adding tenant, user, and record IDs to metric labels without limits.
- How aggregate metrics, sampling links, and controlled tenant diagnostics are combined.

### 10.4 Observing Asynchronous Links and Derived Data
- Queue backlogs, retries, dead letters, shared recalculation delays, and stuck approval tasks.
- End-to-end observability from successful API response to final business completion.
- Observing the relationships between version releases, metadata modifications, and exceptions.

### 10.5 Alert and Resolution Closed Loop
- Set alerts using service objectives and user impact, distinguishing between immediate handling and trend observation.
- Alert aggregation, troubleshooting entry points, runbooks, recovery verification, and post-mortem analysis.
- Evolve from minimal viable monitoring progressively, evaluating collection costs and sensitive information risks.

**Proposed Matching Example**: The observability chain where tasks are submitted and approval is completed, the business metric table, and the troubleshooting path for a single shared latency.

## Confirmed Scope and Order of Writing

1. **Articles and Scope**: Should the above 10 articles be retained? Are there any sections that need to be split, merged, or removed?
2. **Content Focus**: Currently, the emphasis is on business abstraction, data structures, and engineering trade-offs; external products serve as validated use cases and do not replace design derivation.
3. **Use Case Selection**: Currently, a unified project management SaaS product is used; real project experience will only be included after you provide it or confirm it; no fabricated implementation results or performance data will be included.
4. **Depth of Expansion**: The main text plans to include concept diagrams, necessary table structures or pseudocode, as well as failure scenarios; a complete framework implementation is not assumed by default.
5. **Suggested Writing Sequence**: Business Relationships → ABAC → Sharing Rules → Identity → Approval and Processes → Security and Auditing → Forms and Views → Language → Time Zone → Service Monitoring. The identity concept will first be briefly defined in the permissions section, followed by a dedicated section for its expansion.

The first draft of the main text has been completed, and technical illustrations, references, and inter-article links have been added. Subsequent revisions can proceed based on the review comments for each article.
