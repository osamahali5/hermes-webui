---
title: Data Pipeline
tags: [data, etl, warehouse, scheduling]
---

# Data Pipeline Playbook

Stand up an ETL/ELT pipeline you can trust: idempotent transforms, scheduled
runs, data-quality checks, and clear lineage from source to warehouse.

## Architecture

```
sources → ingest (raw) → staging → transform → marts → consumers
                                    │
                              quality checks + lineage
```

- **Raw** — land source data untouched (append-only). The replay point.
- **Staging** — typed, deduped, minimally cleaned.
- **Transforms** — business logic, joins, aggregates. Tested SQL/models.
- **Marts** — the tables dashboards and apps read. Stable, documented.
- **Consumers** — BI, APIs, ML. Never let them read raw.

## Principles

- **Idempotent by design.** Re-running a job produces the same result. No
  duplicates on retry.
- **Incremental where possible.** Process new/changed rows, not the whole table.
- **Data quality is a gate, not an afterthought.** Nulls, ranges, uniqueness,
  referential integrity — checked before publishing.
- **Schema changes are migrations.** Land the schema change and the transform in
  the same review.
- **Lineage is documented.** For every mart column, you can name its source.

## Build order

1. **Ingest** — connectors that land raw data with a load timestamp.
2. **Staging** — typed models, deduped on a natural key.
3. **Transforms** — one model per concern, tested (`not_null`, `unique`,
   `accepted_values`, `relationships`).
4. **Schedule** — cron/orchestrator with retries and alerting on failure.
5. **Quality** — assertions run post-load; a failed check blocks publication.
6. **Observability** — freshness, row counts, and failure alerts per job.

## Definition of done

- [ ] Every job is idempotent (re-run is safe)
- [ ] Incremental load keyed correctly
- [ ] Data-quality checks defined and enforced
- [ ] Freshness + failure alerting in place
- [ ] Lineage documented for each mart
- [ ] Backfill procedure documented and tested

## Templates

- `templates/schema.sql` — raw / staging / mart table shapes.
- `templates/pipeline.md` — the pipeline spec + runbook.
