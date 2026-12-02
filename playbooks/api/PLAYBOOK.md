---
title: API Service
tags: [api, openapi, rest, contract]
---

# API Service Playbook

Build and document a versioned HTTP API that clients can rely on: contract-first,
consistent, and secure by default.

## Contract first

1. **Write the OpenAPI spec before the code.** The spec is the source of truth;
   the implementation conforms to it.
2. **Version from day one.** `/v1/...`. Adding a field is compatible; changing
   or removing one is not, and needs a new version.
3. **Model resources, not actions.** `POST /orders`, not `POST /createOrder`.

## Conventions

- **Methods** — GET (read, safe), POST (create), PUT/PATCH (update), DELETE
  (remove). GET never mutates.
- **Status codes** — 200/201/204 for success, 400 (bad input), 401
  (unauthenticated), 403 (unauthorized), 404 (missing), 409 (conflict), 429
  (rate-limited), 5xx (server).
- **Errors** — one shape everywhere:
  ```json
  { "error": { "code": "invalid_param", "message": "...", "field": "email" } }
  ```
- **Pagination** — cursor-based for large sets; never return unbounded lists.
- **Idempotency** — mutating endpoints accept an `Idempotency-Key` header.

## Security

- **Authn** — Bearer tokens (OAuth2 / JWT) or API keys; never in the URL query.
- **Authz** — check object ownership on every read and write, not just the route.
- **Rate limiting** — per key + per IP; return `429` with `Retry-After`.
- **Input validation** — reject unknown fields; validate types and ranges.
- **No secrets in responses.** Ever.

## Testing

- **Contract tests** — assert responses against the OpenAPI schema.
- **Auth matrix** — for each endpoint, test anonymous / owner / non-owner.
- **Error cases** — malformed input returns the documented error shape.

## Definition of done

- [ ] OpenAPI spec committed and lint-clean
- [ ] Auth + authz tested per endpoint
- [ ] Errors use the single documented shape
- [ ] Pagination + rate limiting in place
- [ ] Contract tests pass in CI
- [ ] `CHANGELOG` / version bump for breaking changes

## Templates

- `templates/openapi.yaml` — a minimal spec to extend.
