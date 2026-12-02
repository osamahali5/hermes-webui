# Pipeline spec & runbook

## Overview

| Field    | Value                                  |
|----------|----------------------------------------|
| Name     | <pipeline name>                        |
| Owner    | <team / person>                        |
| Schedule | `0 * * * *` (hourly)                   |
| SLA      | data fresh within 2h                   |

## Sources

| Source | Method | Frequency | Notes            |
|--------|--------|-----------|------------------|
| <api>  | pull   | hourly    | incremental by ts |

## Lineage

- `raw.events` → `staging.events` → `marts.daily_active_users`

## Quality checks

- not_null, unique, accepted_values, relationships, freshness (see `schema.sql`)

## Runbook

**Rerun a failed job**
```
<command to re-run; must be idempotent>
```

**Backfill a date range**
```
<command>
```

**Escalation**
- On failure: alert fires to <channel>. Owner triages within <SLA>.

## Known limitations

- <e.g. late-arriving events handled up to 48h>
