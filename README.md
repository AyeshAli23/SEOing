# SEOing

[العربية](README.ar.md)

SEOing is a command-line tool for technical SEO. It audits pages, checks structured data, flags keyword problems, and produces a fix list ranked by impact and effort. It handles Arabic and English pages.

It does not predict rankings, and it does not invent search volumes. Every number in a report comes from the page or API it was measured on.

## Status

| Phase | Scope | Status |
|---|---|---|
| 0 | Project setup, CLI, tests | Done |
| 1 | On-page audit: titles, descriptions, canonicals, noindex, headings, alt text, broken links | Done |
| 2 | Schema checks: FAQPage, Product/Offer, Organization | Done |
| 3 | Speed: PageSpeed Insights and Core Web Vitals | Done |
| 4 | Keyword ideas (Autocomplete) and phrase overlap across pages, Arabic and English | Done |
| 5 | Markdown and HTML reports with a prioritized fix list | Done |
| 6 | Summary at the top of each report, rule-based (no API key). AI summary not built | Done |
| 8 | Local website with forms for audit, speed, keywords and overlap (`toolkit serve`) | Done |
| 7 | Demo run on a public site (taqneen.com) and a case study. Screen recording not made | Done |

The full plan is in [docs/PLAN.md](docs/PLAN.md).

## Documentation

- [Usage guide](docs/USAGE.md): every command, option, and rule, with examples
- [دليل الاستخدام بالعربية](docs/USAGE.ar.md)

## Install

Requires Python 3.12 or newer.

```bash
git clone https://github.com/AyeshAli23/SEOing.git
cd SEOing
pip install -e ".[dev]"
```

## Usage

```bash
toolkit --help
toolkit version
```

Full instructions for every command are in [docs/USAGE.md](docs/USAGE.md).

    toolkit audit-file page.html --url https://example.com/page/
    toolkit audit https://example.com/ --keyword "تتبع المركبات" --check-links

## Configuration

No API keys are stored in the repository. Keys are read from environment variables:

| Variable | Used by | Required |
|---|---|---|
| `PSI_API_KEY` | PageSpeed Insights (Phase 3) | Optional, raises the daily quota |

## Development

```bash
pytest
```

Changes follow the rules in [CLAUDE.md](CLAUDE.md): one phase at a time, tests before code, no invented metrics.

## Limits

- Audits read the HTML a page returns. Pages that build content with JavaScript may show less than a browser does.
- Free sources do not provide reliable keyword volumes or rankings. The tool reports keyword ideas and trends, not volumes.
- Search Console data is needed for traffic analysis, and it is not part of v1.

## License

MIT

Case study: [auditing taqneen.com](docs/CASE_STUDY.md), a real run with its outputs in `examples/taqneen/`.
