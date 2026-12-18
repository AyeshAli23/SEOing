# SEOing: plan

## Goal
A CLI that does the repetitive parts of technical SEO and writes a prioritized fix list. Honest about limits: it does not predict rankings.

## Scope for v1
- On-page audit: titles, meta descriptions, duplicate and stuffed keywords, canonicals, noindex, H1 count, image alt text, broken internal links.
- Schema checks: FAQPage, Product/Offer, Organization (validity, types, coordinates, URLs).
- Speed: PageSpeed Insights API (free key) or Lighthouse CLI for Core Web Vitals.
- Keyword ideas: Google Autocomplete and Google Trends (unofficial, free). No search volume claims.
- Report: Markdown and HTML, ranked by impact and effort.
- Optional AI summary with a rule-based fallback.

## Out of scope for v1
Dashboard, automatic site changes, ranking predictions, paid keyword volumes, backlink analysis.

## Phases
0. Setup: repo, CLI skeleton, tests. (done)
1. On-page audit with fixture tests, polite crawling and CSV/Markdown reports. (done)
2. Schema checks: JSON-LD validity, FAQ answers, Offer prices, Organization types, coordinates, logo URL, postal codes. (done)
3. Speed checks with PageSpeed Insights (lab data, mobile and desktop). (done)
4. Keyword ideas (Google Autocomplete) and phrase overlap across pages, Arabic and English. (done; Google Trends deferred, its library is unofficial)
5. Reports (Markdown and HTML) with a prioritized fix list. (done; effort values are estimates per rule)
6. Summary. Rule-based summary built from the audit data (done). The optional AI summary is not built: it needs a paid API key, and the project was asked to run without one.
8. Local website: the four tools in a browser (toolkit serve). Done; it is meant for your own machine. Hosting it publicly needs rate limits and authentication first.
7. Portfolio: run on a public demo site, case study (done, taqneen.com; speed not measured without PSI_API_KEY). The 60-second screen recording is not made.

## Definition of done per phase
Tests pass, the README is updated, and the phase is committed.
