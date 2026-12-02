-- Replace placeholders. Adjust types to your warehouse (Postgres shown).

-- ── Raw: land everything, never mutate ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS raw.events (
    _loaded_at   timestamptz NOT NULL DEFAULT now(),
    _source      text        NOT NULL,
    payload      jsonb       NOT NULL
);

-- ── Staging: typed + deduped on a natural key ───────────────────────────────
CREATE TABLE IF NOT EXISTS staging.events (
    event_id     text        PRIMARY KEY,
    user_id      text        NOT NULL,
    event_type   text        NOT NULL,
    occurred_at  timestamptz NOT NULL,
    _loaded_at   timestamptz NOT NULL DEFAULT now()
);

-- ── Mart: the table consumers read ──────────────────────────────────────────
CREATE TABLE IF NOT EXISTS marts.daily_active_users (
    day          date        PRIMARY KEY,
    active_users integer     NOT NULL,
    _updated_at  timestamptz NOT NULL DEFAULT now()
);

-- ── Quality checks (run as assertions after load) ───────────────────────────
-- not_null:           staging.events.event_id
-- unique:             staging.events.event_id
-- accepted_values:    staging.events.event_type
-- relationships:      staging.events.user_id -> dim.users.id
-- freshness:          marts.daily_active_users._updated_at within 24h
