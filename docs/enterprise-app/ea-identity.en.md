---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-identity'
tags: ["EA"]
---

# Identity Modeling | Separating Accounts, People, and Organization Memberships

Many systems start with just one `user` table: login name, password, name, department, and role are all stored in it. This is convenient for internal tools of a single organization, but once turned into SaaS, some difficult-to-answer issues arise.

If the same person joins two companies using one account, which company should be entered for the department? If a customer deactivates a departing member, should access to the other company also be denied to that person? After an email address is reassigned by the company, does the new employee inherit the tasks of the original employee?

These issues stem from several different concepts being packed into the same table. We need to first separate login identities, accounts, and organizational members, and then decide which business relationships reference which identity.

## 1. From "Who Logged In" to "Acting on Whose Behalf"

The Login Account answer explains how to identify a user; the Tenant Member answer describes the eligibility of this account within an organization; Department and Position descriptions outline organizational relationships; Business Roles, in turn, specify responsibilities within a particular project or process.

| Concept | Example | Lifecycle |
| --- | --- | --- |
| Login Binding | External identifier of a certain enterprise identity provider | Changes with authentication access and binding relationships |
| Account | Platform account A17 | Can join multiple tenants |
| Tenant Member | M23, a member of Company A for A17 | Can be independently deactivated by Company A |
| Organizational Role | M23 belongs to the Delivery Department and concurrently serves as supervisor | Changes with organizational adjustments |
| Project Role | M23 is the owner of project P8 | Changes with specific business contexts |

The personal profiles of natural persons may also exist independently of these concepts. However, it is typically unnecessary for the system to establish a cross-enterprise "global natural person record." Whether to merge the same individual should be determined by the product scope and privacy boundaries, rather than automatically merging records whenever the same name is encountered.

[![A single account is bound to multiple external login identities and has independent members in two tenants; the task references the members of the tenant it resides in.](media/ea-identity.svg)](media/ea-identity.svg)

## 2. Stable identifiers should remain at the correct layer

Below is a minimal logical model that does not include the full implementation of passwords and sessions:

```text
account(account_id, status)
external_identity(provider_config_id, issuer, subject, account_id)
tenant_member(tenant_id, member_id, account_id, status, auth_version)
organization_assignment(tenant_id, member_id, department_id, position_id)
```

When using OpenID Connect, the specification guarantees the stability and uniqueness of the combination of the issuer `iss` and the subject `sub`; email does not provide such a guarantee. Therefore, external identities should be identified based on verified issuers and subjects, while retaining the scope of authentication configuration; identities from two providers cannot be automatically merged solely based on email.[OpenID Connect Core §5.7](https://openid.net/specs/openid-connect-core-1_0.html#ClaimStability)

Account merging should also be a controlled operation, requiring proof of control over the relevant identities and audit logging. Whether enterprise authentication and personal authentication are permitted to be bound to the same account further requires clear tenant policy.

Task owners and approvers typically reference tenant members rather than login accounts. This way, even after a member leaves the organization, historical tasks can still clarify "who was responsible at that time." When creating records, it is possible to retain both the operating account, the member, and the necessary display snapshot simultaneously; the snapshot is used for historical presentation and should not serve as the basis for current authorization.

Do not treat email addresses or names as immutable primary keys. They may change, duplicate, or be reclaimed. Service accounts should also have a clear subject type and scope of ownership, to prevent them from masquerading as a real employee and retaining permissions over an extended period.

## 3. Successful login does not equate to obtaining business access

A single request may go through the following process: validating login credentials, locating the platform account, selecting the target tenant, verifying current membership, and then constructing the access context within the tenant.

```text
context = {
  account_id,
  tenant_id,
  member_id,
  principal_type,
  membership_version,
  authentication_method
}
```

Tenant selection can come from the interface or domain name, but the server must reconfirm whether the account is eligible to access. The `tenant_id` in the request header cannot be directly treated as a trusted identity.

When the client switches organizations, it should synchronously switch the session context and local data cache to prevent brief display of content from the old organization. The server must still validate the correct scope for each request and cannot rely on the frontend indicating that the switch has been completed.

Long-lived tokens may carry outdated member status even if the signature is correct. Requirements can be met through short-lived sessions combined with server-side state checks, authorization versions, or revocation mechanisms. The specific combination depends on the acceptable revocation delay; simply shortening the expiration time does not equate to immediate deactivation.

## 4. A complete path is required for member resignation

Disabled members should first block new operations, and then process tasks and resources. It can be designed in the following order:

1. Deactivate and upgrade the authorization version in the authoritative member record, causing the business entry point to reject old qualifications.
2. Invalidate the access qualifications for relevant sessions, API credentials, and background tasks.
3. Clean up group membership relationships, trigger shared recalculation, and process ongoing tasks.
4. Transfer ownership responsibilities, and route pending approval items to designated individuals or the administrator queue.
5. Retain historical signatures and audit references, and handle personal profiles in accordance with retention rules.

This is not a large transaction that must be fully synchronized. Security boundaries take effect first, and subsequent work is driven by retryable tasks; each step should have status and failure records.

"Deactivating a member" is also different from "deactivating an account." Company A's administrator can only manage Company A members and cannot prevent users from logging in at Company B either. Platform-level ban is another set of permissions and operational path.

When rejoining, whether to restore the original member or create a new member should be determined based on business semantics. If it constitutes a new employment relationship, creating a new member is often easier to avoid the automatic restoration of old permissions and pending items; if restoration is permitted, organizational relationships and authorizations must also be reassessed, and the status cannot simply be changed back to active.

## 5. External catalogs provide input and should not take over all business semantics

The enterprise directory can synchronize departments, employee identifiers, and deactivation status. However, directory deletion does not necessarily equate to business data deletion, nor do role changes necessarily equate to project permissions changes. External identifier mappings, synchronization versions, and conflict resolution rules should be maintained to convert directory events into explicit member changes within the system.

Multi-user simultaneous editing, out-of-order synchronization events, and full-scale correction after connector downtime all need to be considered. For sensitive operations, the source—whether an administrator, the user themselves, or directory sync—should also be logged, to facilitate explaining why a particular member has lost access.

Between SaaS and stand-alone deployment, what can be replaced are authentication access and directory adaptation; tasks and approvals should rely as much as possible on a stable member model. In this way, if a customer switches to a different single sign-on method, they do not need to migrate all person references in the business tables together.

The identity layer provides clear principals and lifecycles; only then can [permissions](ea-permission-abac.md) and [processes](ea-workflow.md) respond consistently to changes. Deactivating a person from the organization should be a traceable business operation.

---

[Series Overview](ea-index.md) · Previous: [Sharing Rules](ea-data-access.md) · Next: [Approval and Workflow](ea-workflow.md)
