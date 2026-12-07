---
date: 2026-12-07T12:00:00+08:00
slug: 'ea-i18n-timezone'
tags: ["EA"]
---

# Time Zone Localization | Correct Timestamps Do Not Guarantee Correct Business Logic

When discussing time storage, one often hears "store uniformly in UTC." For the moment an event occurs, this is a very practical convention. However, birthdays, task deadlines, and "meet at 9:00 local time every Monday" cannot be explained solely by this convention.

What enterprise applications truly need unified is the business meaning of time. Whether a value represents the same instant globally or a date on a local calendar determines how it should be stored, transformed, and queried.

## 1. First, distinguish time types

| Business Field | Meaning | Example Model |
| --- | --- | --- |
| Creation Time | The moment an event has occurred | Time with a defined offset, stored according to a unified convention |
| Birthday, Tasks Expiring Only by Day | Pure date | `date`, no time zone conversion performed |
| Appointment Time at a Specific Location | Local time and associated time zone | Local date and time, time zone, disambiguation policy; the moment is obtained after confirmation |
| Weekly Meeting | Periodic local calendar rule | Day of week, moment, time zone, and recurrence rule |
| Actual Duration | The length of time between two moments | Duration with a defined unit |

For example, if "deadline: December 7" does not specify a particular time, it may simply be a date. If the product stipulates that expiration occurs at the end of the day, it is also necessary to clarify whether calculations should use the project's time zone or the organization's time zone. One must not first convert it to UTC midnight and then expect all regions to display the same day.

[![Event moments, pure dates, and periodic schedules are modeled separately; local date boundaries are converted to UTC half-open intervals for querying.](media/ea-timezone.svg)](media/ea-timezone.svg)

## 2. Offset cannot replace time zone

`+08:00` represents an offset, while `Asia/Shanghai` identifies a time zone with historical data and rules. For future schedules, storing only the current offset may be insufficient because local rules can change.

The IANA Time Zone Database records historical rules for each region and updates them as policies change. Therefore, time zone data carried by enterprise applications, operating systems, or runtimes also constitutes a dependency that requires management. [IANA Time Zone Database](https://www.iana.org/time-zones)

Event timestamps can be represented in the API using either `Z` or an explicit offset, and then stored according to a unified convention. The actual semantics of database field types must be confirmed: some types retain the timestamp without retaining the original time zone name. Therefore, if it is necessary to reconstruct "which region the user used to create the appointment," the original time zone and the required input should be saved additionally.

The pure date API uses `YYYY-MM-DD`; the client processes by date and does not go through a time parsing path that would automatically introduce the local timezone. Explicit type conventions should also exist between the database connection, the application, and the browser, to prevent one layer from silently adding a default timezone.

## 3. Daylight Saving Time Makes Local Time Non-Unique

Taking 2024 in New York, USA as an example, when the time jumps from 2:00 a.m. to 3:00 a.m. on March 10, `02:30` does not occur; after the time rollback on November 3, `01:30` will occur twice. The system needs to clarify: whether non-existent times should trigger input rejection or be postponed, whether duplicate times should select the earlier or later occurrence, and whether users should be prompted for confirmation.

The Python `zoneinfo` documentation describes how `fold` resolves ambiguity for duplicate local times. It does not imply that simply appending a time zone guarantees the existence of the input; non-existent local times still need to be checked against business rules. [Python zoneinfo](https://docs.python.org/3/library/zoneinfo.html)

Similarly, "nine o'clock local time every day" and "every twenty-four hours" are not equivalent. The former advances according to the calendar and then parses the time based on the rules for that day; the latter adds a fixed duration along the timeline, and when an offset changes, the local clock time may change.

Periodic planning is suitable for storing original local rules and progressively calculating future execution times; it is not necessary to generate results for multiple years at once. After time zone rules are updated, unexecuted schedules can be recalculated and the changes recorded; events that have already occurred retain their original timestamps and cannot have their facts rewritten due to new rules.

## 4. To query "today", one must first determine whose today it is

Assume the report uses the Shanghai time zone and queries task creation records for December 7, 2026. First, determine the start of this day and the start of the following day in the Shanghai time zone, then convert each to UTC:

```text
当地范围：[2026-12-07 00:00 +08:00, 2026-12-08 00:00 +08:00)
UTC 范围：[2026-12-06 16:00Z,       2026-12-07 16:00Z)
```

```sql
SELECT id, title
FROM task
WHERE tenant_id = :tenant_id
  AND created_at >= :start_instant
  AND created_at < :end_instant;
```

This fragment only displays the time condition; authorization scope should also be injected during actual execution. Using a half-open interval can prevent precision loss caused by concatenating `23:59:59.999`. The start of the next day should be determined according to the local calendar, rather than always adding twenty-four hours to the UTC start point; in regions with daylight saving time, a day may be shorter or longer.

```python
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

report_day = date(2026, 12, 7)
zone = ZoneInfo("Asia/Shanghai")
start = datetime.combine(report_day, time.min, tzinfo=zone)
end = datetime.combine(report_day + timedelta(days=1), time.min, tzinfo=zone)
start_utc = start.astimezone(timezone.utc)
end_utc = end.astimezone(timezone.utc)
```

This example applies to the aforementioned Shanghai date. Historical or special rules in certain time zones may render midnight itself invalid or non-unique; the general-purpose library still needs to define a boundary resolution strategy, and the example should not be extended into the conclusion that "any region is always safe."

## 5. Reports, SLAs, and Backend Scheduling

User time zones are suitable for individual display, organization or project time zones are suitable for shared business boundaries, and report time zones determine the bucketing criteria. The interface should display the actual time zone being used in places where ambiguity may arise. Fixed reports can preserve the time zone and statistical criteria, preventing different individuals from seeing different "total yesterday" values while being unable to compare them.

The SLA also needs to distinguish between fixed duration and working hours. "Respond within four hours" may refer to four consecutive hours or four hours within a work calendar; the latter requires timezone, holidays, and shift schedules, and cannot be determined solely by subtracting timestamps.

The scheduler uses a stable execution identifier, such as plan ID combined with the plan execution time, along with unique constraints and idempotent consumption, to prevent multiple business executions caused by restarts or repeated scans. Whether to rerun, merge, or skip after missing the execution time should also be an explicit policy.

## 6. Verifying Semantics via Boundary Samples

Test a fixed clock, rather than relying on "now" at the time of running the test. Cover at least pure date display across regions, year-end boundaries, missing and duplicate times during daylight saving time, offsets that are not whole hours, and queries where a day is not twenty-four hours long.

After the system upgrades time zone data, it is also necessary to conduct spot checks on future planned changes and confirm whether historical reports require a fixed rule version. Monotonic clocks can be used for runtime duration and timeout calculations, while wall clocks are used for business occurrence times and audit times; the two serve distinct purposes.

Time processing begins with business modeling; the display transformation is merely the final step. Only after types and definitions are clarified do queries, notifications, and scheduling share a common interpretation.

---

[Series Overview](ea-index.md) · Previous: [Localization - Languages](ea-i18n-language.md) · Next: [Service Monitoring](ea-observability.md)
