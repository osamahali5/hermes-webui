---
title: <Finding title>
severity: Critical | High | Medium | Low
cwe: CWE-XXX
affected: <component / URL>
---

# <Finding title>

**Severity:** High · **CWE:** CWE-79 · **Affected:** `POST /api/foo`

## Summary

One paragraph: what the issue is and why it matters.

## Impact

What an attacker can achieve. Be concrete: "an authenticated user can read
another tenant's records."

## Evidence

Request / response or step-by-step reproduction:

```
1. Log in as user A
2. Send: GET /api/records/123  (owned by user B)
3. Observe: 200 OK with B's data
```

```
HTTP/1.1 200 OK
{"id":123,"owner":"B","data":"..."}
```

## Remediation

Specific fix guidance:

- Enforce object-level authorization on the lookup, not just authentication.
- Add a regression test asserting a cross-tenant read returns 404.

## References

- <OWASP link>
- <CVE / advisory>
