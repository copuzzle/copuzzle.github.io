---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-i18n-language'
tags: ["EA"]
---

# Language Localization | System Design Beyond Text Translation

When enterprise software integrates with a second language, it typically starts with buttons and menus. However, more issues soon arise: how should fields defined by the customer themselves be translated? Should notifications use the sender's or the recipient's language? Once users split the interface into English, should project names be automatically translated?

These issues require first distinguishing the source and purpose of the content, and then determining the resource structure, language selection, and delivery process. The following still uses the multi-tenant project management SaaS as an example.

## 1. Different content requires different policies

| Content | Example | Example Handling Method |
| --- | --- | --- |
| System Copy | Save, task creation failed | Product maintenance translation assets |
| Tenant Metadata | Custom object and field names | Allow tenant to configure multilingual labels |
| Enum Labels | High priority, pending | Stable encoding maps to different language texts |
| User Content | Task description, comments | Preserve original text; translation as a separate capability |

Switch the interface language without overwriting the original text entered by the customer. To support content translation, you may additionally store the translated text, source, and generation time, and explicitly indicate whether it is human translation or machine translation. This document discusses only the localization of interfaces and metadata, and does not treat automatic translation of all business data as the default behavior.

## 2. Separate stable code from display text

Store `priority=high` in the database, do not store the display text "high". The former is used for rules, filtering, and APIs, while the latter is determined by the current language. Fields also use the stable `field_id`; display names are maintained separately:

```text
field_definition(tenant_id, field_id, value_type, default_label)
field_translation(tenant_id, field_id, locale, label, description)
```

Renaming a tag does not change the field ID; deleting a translation also does not affect historical filter conditions. System copywriting can use resource files, and tenant-customized tags can be stored in the database and then read via the unified resource resolution API.

Language selection and resource fallback are two distinct matters. First, determine the request language based on the entry point; then, when translations are unavailable in that language, search for available resources. The following product convention may be adopted: explicit user selection takes precedence, followed by tenant defaults, and finally product defaults; for tags such as `zh-Hant-TW`, then search for parent-level resources according to the designed matching rules—do not arbitrarily truncate them and assume the semantics are necessarily appropriate.

[![First, determine the language context, then parse tenant coverage and system resources; in the absence of these, fall back per convention to maintain stable fields and enumeration codes.](media/ea-language.svg)](media/ea-language.svg)

For tenant overrides, it is recommended to first match tenant resources according to the target language, then look up system resources in the same language, and finally fall back to the fallback language. Otherwise, an override value for the tenant's default language may accidentally mask target-language translations already provided by the system.

## 3. Sentences cannot be pieced together by words

"You have" plus a number plus "items to do" may be valid in one language, but becomes invalid with a different word order. The complete sentence should be submitted to the translation resource, and named placeholders should be used.

For example, ICU MessageFormat can express plural branches; below is a brief English example used to explain the structure:

```text
{count, plural,
  one {You have # pending task.}
  other {You have # pending tasks.}
}
```

The actual branch should be determined by the rules of the target language; not all languages have only two forms, singular and plural. The ICU documentation also recommends providing translators with complete sentences and context, rather than large numbers of fragments that are difficult to combine.[ICU Message Format Description](https://unicode-org.github.io/icu/userguide/format_parse/messages/)

Formatting also involves numbers, currencies, and dates. Language region affects display conventions, while currency codes and time zones remain independent business inputs. Switching languages should not convert the Chinese yuan to US dollars, nor should it automatically change task deadlines.

Sorting project names and full-text search are separate capabilities. Sorting requires explicit collation rules, while search may require language-specific tokenization and indexes. Translating menus does not mean search supports that language. The first release can state its supported scope and validate it using real examples in the target language.

## 4. Backend Tasks Do Not Match the Current Page

The API can accept language preferences, but the allowed values need to be validated; the language only affects rendering and cannot alter the authorization context. The error response should preferably include stable error codes and structured parameters, with the presentation layer generating the human-readable messages:

```json
{
  "code": "TASK_DUE_DATE_INVALID",
  "params": {"field_id": "f-due"},
  "request_id": "req-21"
}
```

The external API may provide localized messages simultaneously, but the client should not determine the error type by matching message strings.

Notifications, emails, reports, and exports require explicit policies:

| Scenario | Example Language Selection | Is Snapshot Saving Required? |
| --- | --- | --- |
| Notification for a single recipient | Recipient's preference at send time | Save the final content for auditability |
| Single shared report generation | Explicit selection by requester | Save language, time zone, and configuration version |
| System report with no explicit recipient | Tenant default language | Record the actual language used |
| Multi-person subscribed email | Render separately per recipient | Record delivery results for each recipient |

If the export requirement is reproducible, language and format configurations should be fixed at task creation; if notifications are to use the latest preferences, they should be parsed at send time. Both approaches are valid, and decisions must not rely on the default language of the execution machine.

## 5. Translation also requires a delivery process

Resources should be managed alongside feature versions. The new documentation includes use cases, placeholder types, and length limits; missing placeholders, inconsistent spellings, and duplicate resource keys can be automatically checked.

Pseudo-localization can expand strings and replace characters to help reveal hard-coded text and truncation. Layout checks should also cover long button labels, narrow screens, line wrapping, and any writing directions required by the target language. The existence of resource files alone does not mean multilingual support is complete.

Independent customer deployment may require overriding some terms. The override layer can be separated from the product resources; during upgrades, check for deprecated keys and newly added placeholders to avoid being unable to merge updates after directly modifying the product resources.

The cache should also include the language and resource version. Caching tags solely by field ID will cause users in different languages to see overlapping results; writing all display text into business facts will turn translation modifications into data migrations.

Language localization ultimately needs to ensure that stable business code does not change with the display language, that the same usage scenario has a clear language origin, and that there is still an interpretable fallback when resources are missing. The business semantics of time also need to be addressed separately in the [Time Zone Chapter](ea-i18n-timezone.md).

---

[Series Overview](ea-index.md) · Previous: [Forms and Views](ea-forms-views.md) · Next: [Localization Time Zones](ea-i18n-timezone.md)
