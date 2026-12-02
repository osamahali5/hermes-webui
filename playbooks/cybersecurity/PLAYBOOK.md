---
title: Cybersecurity
tags: [security, threatmodel, pentest, report]
---

# Cybersecurity Playbook

Run a security engagement that produces findings a team can act on: scoped,
evidence-backed, severity-rated, with remediation guidance.

> **Authorization first.** Never test a system you don't have written
> permission to test. Scope and rules of engagement come before any tooling.

## Phases

1. **Scope & rules of engagement** — what's in scope, what's off-limits, the
   testing window, the emergency contact, and the legal authorization.
2. **Threat model** — assets, actors, entry points, and the trust boundaries
   between them. Use STRIDE to structure it.
3. **Reconnaissance** — passive first (OSINT, DNS, published info), then active
   within scope.
4. **Testing** — authentication, authorization, input handling, secrets,
   dependencies, and misconfiguration. Prefer the OWASP Top 10 as a checklist.
5. **Findings** — each with: title, severity, evidence (reproduction steps),
   impact, and remediation.
6. **Report** — executive summary for leadership, technical detail for engineers.

## Severity (CVSS-informed)

- **Critical** — remote code execution, auth bypass, mass data exposure.
- **High** — privilege escalation, sensitive data access.
- **Medium** — limited-impact issues, requiring a precondition.
- **Low** — hardening gaps, informational.

Every severity is justified with a CVSS vector or a clear rationale.

## Rules

- **Least-impact testing.** Prove the finding with the minimum action; don't
  exfiltrate more than a single record to demonstrate.
- **No production disruption.** If a test risks availability, schedule it and
  get explicit approval.
- **Evidence, not assertion.** A screenshot or request/response pair per finding.
- **Responsible disclosure.** Report privately, give time to fix, then publish.

## Report structure

1. Executive summary (non-technical, 1 page)
2. Scope & methodology
3. Findings by severity (with evidence + remediation)
4. Systemic themes
5. Prioritized remediation roadmap

## Definition of done

- [ ] Written authorization on file before testing began
- [ ] Every finding has evidence and a reproduction path
- [ ] Severities justified
- [ ] Remediation is specific and prioritized
- [ ] Report delivered through a private channel

## Templates

- `templates/finding.md` — a single-finding report template.
