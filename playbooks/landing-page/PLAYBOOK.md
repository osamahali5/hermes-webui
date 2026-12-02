---
title: Landing Page
tags: [marketing, html, tailwind, conversion]
---

# Landing Page Playbook

Ship a fast, focused marketing landing page that converts. One page, one job,
one primary call to action. Everything below exists to serve that CTA.

## Goal

A single static page — hero, proof, features, pricing, FAQ, CTA — that loads in
under ~1 second on mobile and reads clearly at 360px wide.

## Before you write markup

1. **Name the one action.** Newsletter signup? Demo request? Purchase? If there
   are two CTAs, one is a link and the other is a button.
2. **Write the headline first.** It states the outcome the visitor gets, not the
   product's category. "Ship your taxes in 20 minutes" beats "Tax software."
3. **Pick the proof.** One concrete number, logo, or testimonial per claim. No
   claim without evidence.

## Page structure (in order)

- **Hero** — headline, one supporting sentence, primary CTA, one visual.
- **Social proof** — logos, a headline metric, or a short quote.
- **Problem → solution** — two or three lines contrasting the before/after.
- **Features** — a 3-column grid; each item = icon, benefit title, one sentence.
- **How it works** — 3 numbered steps.
- **Pricing** — 2–3 tiers, middle one highlighted; annual/monthly toggle.
- **FAQ** — 5–8 questions pulled from real objections.
- **Final CTA** — restate the offer, repeat the button.

## Build rules

- **Static first.** Plain HTML/CSS is the default. If you must, Tailwind via CDN
  is acceptable for a prototype; ship a compiled stylesheet for production.
- **No layout shift.** Set explicit `width`/`height` (or `aspect-ratio`) on every
  image and embed. Reserve space for anything that loads late.
- **Mobile is the default view.** Design at 360px, then widen. Test 360 / 768 /
  1280.
- **Accessibility.** One `<h1>`, semantic landmarks (`<header> <main> <footer>`),
  ≥4.5:1 text contrast, visible focus states, `alt` on every meaningful image.
- **Performance.** Defer non-critical JS, lazy-load below-the-fold images,
  serve modern image formats, keep total page weight under ~500 KB.

## Copy checklist

- [ ] Headline names the outcome
- [ ] Every claim has a number, name, or quote
- [ ] CTA verb is specific ("Start free", not "Submit")
- [ ] No jargon the visitor wouldn't say out loud

## Definition of done

- [ ] Renders correctly at 360 / 768 / 1280 px
- [ ] Lighthouse Performance + Accessibility ≥ 90 on mobile
- [ ] Primary CTA wired to a real destination
- [ ] Meta title + description + Open Graph image set
- [ ] No console errors

## Templates

- `templates/index.html` — a semantic, mobile-first starting point you can
  extend. Replace placeholder copy; keep the structure.
