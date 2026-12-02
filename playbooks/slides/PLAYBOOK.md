---
title: Slide Deck
tags: [presentation, revealjs, deck]
---

# Slide Deck Playbook

Turn an outline into a clean, exportable presentation. Optimized for being
*spoken over* — the slides support you, they don't compete with you.

## Structure

1. **Title** — the one-line thesis, your name, date.
2. **Agenda** — 3–5 sections, no more.
3. **Context** — why this matters now (one slide).
4. **Body** — one idea per slide. Sections separated by a divider slide.
5. **Ask** — the specific decision or action you want.
6. **Appendix** — backup detail for Q&A.

## Slide rules

- **One idea per slide.** If a slide needs a paragraph, it's two slides.
- **6 words per line, 6 lines per slide** is the ceiling, not the target.
- **No walls of text.** Put detail in speaker notes, not on the slide.
- **Charts over tables.** If you must table, highlight the one row that matters.
- **Consistent template.** Same title position, same font sizes, same accent
  color throughout.
- **Legible from the back.** Body text ≥ 24px; titles ≥ 40px.

## Speaker notes

Every content slide gets notes: what you'll say, the transition to the next
slide, and any number you need to cite. Notes are where nuance lives.

## Export

- **HTML (reveal.js)** — the default; present in any browser, version-control it.
- **PDF** — for handouts and email. Print each slide to a page.
- **PPTX** — only when a client mandates it.

## Definition of done

- [ ] Thesis is stated on slide 1, restated on the Ask slide
- [ ] One idea per slide; no slide exceeds the 6×6 ceiling
- [ ] Speaker notes on every content slide
- [ ] Deck exports to PDF without layout breaks
- [ ] Timed run-through fits the slot (rule of thumb: ~1 min/slide)

## Templates

- `templates/index.html` — a reveal.js deck shell. Add `<section>` per slide.
