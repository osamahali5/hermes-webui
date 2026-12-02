---
title: Research Brief
tags: [research, citations, analysis, brief]
---

# Research Brief Playbook

Answer a question with evidence. The output is a brief a decision-maker can act
on: what we know, how confident we are, and what we still don't know.

## Process

1. **Scope the question.** Turn the vague ask into one answerable question.
   "Should we use Postgres or MySQL?" beats "evaluate databases."
2. **State the decision it informs.** A brief with no decision attached drifts.
3. **Gather sources.** Prefer primary sources (docs, source code, papers,
   filings) over summaries. Record every source as you go.
4. **Extract claims, not vibes.** Each finding is one sentence + one citation.
5. **Synthesize.** Group findings by theme, not by source.
6. **Call out conflicts.** When sources disagree, say so and say why.

## Confidence levels

Tag every finding:

- **High** — multiple independent primary sources agree.
- **Medium** — one primary source, or several secondary sources agree.
- **Low** — a single secondary source or inference; flag as unverified.

## Brief structure

1. **Question** — one line.
2. **Bottom line** — the answer, with a confidence level.
3. **Key findings** — 3–7 bullets, each with a citation.
4. **Conflicts & gaps** — where the evidence disagrees or is thin.
5. **Recommendation** — what to do next.
6. **Sources** — full list, primary sources first.

## Rules

- **No claim without a source.** If you can't cite it, mark it as your
  inference.
- **Quote precisely.** Paraphrase fairly; quote verbatim when wording matters.
- **Date your evidence.** A 2019 benchmark may not describe 2026 reality.
- **Distinguish "don't know" from "not found."** They mean different things.

## Definition of done

- [ ] One clear question and the decision it informs
- [ ] Every finding cited and confidence-tagged
- [ ] Conflicts and gaps stated explicitly
- [ ] Sources list is complete and reproducible

## Templates

- `templates/brief.md` — the brief skeleton with the sections above.
