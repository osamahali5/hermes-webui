---
title: Infrastructure
tags: [iac, terraform, cicd, cloud]
---

# Infrastructure Playbook

Design, provision, and operate infrastructure as code — reproducibly, with
secrets handled correctly and a rollback you've actually tested.

## Principles

- **Everything as code.** If it wasn't provisioned from the repo, it doesn't
  exist. No console-clicking in production.
- **One environment shape, many instances.** Dev / staging / prod differ by
  variables, not by structure.
- **Immutable and reproducible.** Rebuilding from scratch should be a command,
  not a weekend.
- **Secrets never in git.** Injected from a secret manager or CI, at deploy time.

## Layout

```
infra/
  modules/          # reusable, versioned building blocks
  environments/
    dev/            # per-environment root modules
    staging/
    prod/
  scripts/          # bootstrap + one-off tooling
```

## Build order

1. **Define the target.** Compute, network, storage, DNS, TLS — sketch it first.
2. **Write modules, not monoliths.** A module does one thing and takes inputs.
3. **State is remote and locked.** Never local state for shared infra; enable
   locking so two applies can't race.
4. **Plan before apply.** Always `plan`, review the diff, then `apply`.
5. **CI/CD gate.** `fmt` → `validate` → `plan` on PR; `apply` only on merge to
   the protected branch.
6. **Observability.** Metrics, logs, and alerts wired in the same PR as the
   resource — not bolted on later.

## Safety

- **No destructive command without approval.** No `destroy`, no force-push.
- **Blast radius is explicit.** Know what a `plan` would delete before you run it.
- **Secrets via references.** `{{secret:KEY}}` or a vault lookup — never literals.
- **Rollback is documented and tested.** If you can't roll back, you can't ship.

## Definition of done

- [ ] `validate` + `plan` run clean in CI
- [ ] Remote, locked state configured
- [ ] Secrets injected from a manager, not committed
- [ ] Alerts fire on the resources this change created
- [ ] Rollback procedure written and rehearsed
- [ ] `README` documents how to build the environment from zero

## Templates

- `templates/main.tf` — a minimal module root with variables and outputs.
- `templates/.github-workflows-ci.yml` — fmt/validate/plan CI gate.
