---
title: Document
tags: [writing, spec, report, pdf]
---

# Document Playbook

Write a structured document — spec, RFC, proposal, or report — that a busy
reader can act on. Lead with the conclusion; put the detail behind it.

## Structure

1. **Title + status line** — one line: what it is, its state (Draft /
   Proposed / Accepted), and the date.
2. **Executive summary** — 3–5 sentences. The whole document in miniature:
   the problem, the recommendation, the cost, the ask.
3. **Context / background** — what a new reader must know. Link, don't inline.
4. **Body** — numbered sections, one concern each. Use tables for comparisons,
   diagrams for flows.
5. **Alternatives considered** — what you rejected and why. This is where most
   of the document's credibility lives.
6. **Open questions** — the things you don't yet know, explicitly.
7. **Appendix** — raw data, long lists, prior art.

## Writing rules

- **Conclusion first.** Every section opens with its point, then supports it.
- **One idea per paragraph.** A paragraph with two ideas becomes two.
- **Active voice, plain words.** "We will migrate" not "a migration will be
  undertaken."
- **Numbers over adjectives.** "reduces latency by 40%" not "much faster."
- **Define acronyms on first use.**

## Formatting

- Markdown source of truth; convert to PDF/DOCX for distribution.
- Headings form a clean outline (no skipped levels).
- Tables have a header row and units in the column titles.
- Every claim that isn't common knowledge carries a citation.

## Review checklist

- [ ] Summary stands alone — a reader who reads only it isn't misled
- [ ] Every recommendation has a rationale and a cost
- [ ] Alternatives section is honest, not a straw man
- [ ] Open questions are explicit, not hidden
- [ ] Renders cleanly to PDF (no overflowing tables)

## Templates

- `templates/document.md` — a ready-to-fill structured document skeleton.
