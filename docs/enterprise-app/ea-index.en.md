---
date: 2024-08-08:36:36+08:00
slug: 'ea'
tags: ["EA"]
---

# Enterprise Application Engineering
Building enterprise software involves many layers of decisions. An internal system for a single organization may be relatively simple; a customer-facing SaaS product must also handle differences in industry, organization size, and deployment model.
I have spent the past few years building enterprise project management tools. As the business grew, customers became larger, requirements more diverse, and the software increasingly complex.
This experience has made me more cautious when answering how to build efficient, robust software and the engineering practices around it.

## Challenges

Reviewing the experiences from the past few years, the challenges related to the software component include:

1. Standardized products requiring abstraction implementation are needed to meet the needs of customers across different industries.
2. Trade-offs should be made by considering factors such as customer use cases, scale variations, and deployment modalities differences.
3. Rapidly satisfy product requirements and business needs based on existing technical modules and capabilities.
4. Plan architecture evolution from multiple perspectives to address future business development and drive product upgrades.

## Series Reading Instructions

First drafts of the next 10 articles have been completed according to the [approved writing outlines](ea-outlines.md). They use a project management SaaS product with customizable objects as a running example to discuss business problems, data structures, engineering tradeoffs, and failure scenarios. The table schemas, pseudocode, and SVG illustrations are design examples, rather than descriptions of undisclosed product internals.

It is recommended to read in the order below. Existing EAV and the main body of the wide table are retained; Sharing Rules are expanded from the draft material into the main body, and all newly added entries can be accessed via the site navigation.

## Business Abstraction and Practice

### Data Model
 [Data Model: EAV | Flexibly and freely build business attribute storage at speed ](ea-model-design-eav.md)
 
[ Wide Table in the Data Model ｜ Do Wide Tables Lack Flexibility and Performance? ](ea-model-wide-table.md)


### Business Relationships

[Business Relationships | Objects Can Be Customized, How to Design Relationships](ea-model-relations.md)

### Permission Framework
[ABAC in the Permission Framework | Turning Access Decision-Making into Explainable Policies](ea-permission-abac.md)

[Data Access - Sharing Rules | Transforming Record Sharing into Queryable Data](ea-data-access.md)

### Identity Abstraction

[Identity Abstraction | Why Accounts, Individuals, and Organizational Members Should Be Separated](ea-identity.md)

### Approval and Workflow

[Approval & Workflow | From Status Fields to Evolvable Business Execution](ea-workflow.md)

### Security and Auditing

[Security & Audit | From Preventing Privilege Escalation to Answering What Happened](ea-security-audit.md)

### Forms and Views

[Forms and Views | Turning Metadata into Usable Business Interfaces](ea-forms-views.md)

### Localization - Languages

[Localization Languages | System Design Beyond Translation Texts](ea-i18n-language.md)

### Localization Timezone

[Localization Time Zone | Even if the time is stored correctly, business calculations may still be wrong](ea-i18n-timezone.md)

## Software Engineering
### Service Monitoring

[Service Monitoring | From Service Liveness to Business Normality](ea-observability.md)
