---
title: Full Web App
tags: [app, laravel, auth, database]
---

# Full Web App Playbook

Scaffold a production web application you can actually ship: authentication,
persistence, background work, and a deployable container — with tests from the
first commit.

## Default stack

This fleet is **TALL-first**: Laravel + Livewire + Alpine.js + Tailwind, with
Eloquent for persistence and Pest for tests. Use it unless there's a concrete
reason not to. React is for throwaway prototypes, not the production default.

## Build order

1. **Skeleton** — `laravel new app`, set `.env` (`APP_KEY` via `key:generate`),
   point the database at Postgres/MySQL, run the initial migration.
2. **Auth** — Breeze for session auth or Sanctum for token/API auth. Never
   roll your own password hashing.
3. **Domain model first** — write migrations + Eloquent models + factories +
   relationships before any UI. Seed realistic data.
4. **One vertical slice end to end** — a controller/Livewire component + route +
   view + test for a single real feature. Prove the wiring before breadth.
5. **Background work** — queues for anything slow (email, exports, webhooks);
   Horizon if on Redis. Make jobs idempotent and retry-safe.
6. **UI** — Blade + Livewire components; Alpine for local interactivity; Tailwind
   for styling. Keep components small.
7. **Deploy** — containerize; Coolify for hosting; health check + migrations on
   release. Add a rollback path.

## Non-negotiables

- **Tests from day one.** Feature tests for every route; unit tests for domain
  logic. Run `php artisan test` (Pest) before every commit.
- **No secrets in the repo.** `.env` is git-ignored; `.env.example` documents
  every key with blank values. Verify: `git ls-files | grep -E '(^|/)\.env$'`
  must be empty.
- **Migrations are append-only.** Never edit a shipped migration; add a new one.
- **Validate at the edge.** Form Requests / Livewire validation — never trust
  request input.

## Definition of done

- [ ] Auth works (register, login, logout, password reset)
- [ ] One feature is complete end to end with tests
- [ ] `php artisan test` green; `./vendor/bin/pint` clean
- [ ] Migrations run on a fresh database
- [ ] Secrets out of git; `.env.example` complete
- [ ] Health endpoint returns 200
- [ ] Deploy step documented with a rollback

## Templates

- `templates/compose.yaml` — local dev services (app + database + queue).
- `templates/.env.example` — the environment contract, blank secret slots.
