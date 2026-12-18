# Usage guide

This guide covers every command in SEOing, with examples. For the overview, see the [README](../README.md).

## Before you start

1. Install the tool (Python 3.12 or newer):

   ```bash
   git clone https://github.com/AyeshAli23/SEOing.git
   cd SEOing
   pip install -e ".[dev]"
   ```

2. Check that it runs:

   ```bash
   toolkit version
   ```

## Command 1: audit a saved HTML file

Use this to test a page before it goes live. Save the page's HTML from your browser (View Source, then copy), then run:

```bash
toolkit audit-file page.html --url https://example.com/service-page/
```

Options:

| Option | Required | What it does |
|---|---|---|
| `--url` | Yes | The page's public address. It is used in the report and for the canonical check. |
| `--keyword` | No | A target phrase. The tool reports it if it repeats too often in the title, description or H1. |
| `--csv FILE` | No | Save the issues to a CSV file, for a spreadsheet. |

Example with a keyword check:

```bash
toolkit audit-file page.html --url https://example.com/service-page/ --keyword "تتبع المركبات" --csv issues.csv
```

## Command 2: audit live pages

Use this for pages that are already published.

```bash
toolkit audit https://example.com/ https://example.com/about/
```

What it does:
- Reads robots.txt for each site and skips any page it blocks.
- Waits between requests. The default is 1 second; change it with `--delay`.
- Fetches each page once, and runs the on-page checks.

Options:

| Option | Default | What it does |
|---|---|---|
| `--keyword` | none | Same as in `audit-file`. |
| `--delay` | `1.0` | Seconds between requests. Keep it at 1 or higher for other people's sites. |
| `--check-links` | off | Also tests the internal links on each page and reports broken ones (404, 5xx, or no response). |
| `--csv FILE` | none | Save the issues to CSV. |
| `--report FILE` | none | Save the Markdown report to a file. |

Full example:

```bash
toolkit audit https://example.com/ https://example.com/services/ \
  --keyword "إدارة الأساطيل" --check-links --delay 2 \
  --csv issues.csv --report report.md
```

## Command 3: check page speed

This uses Google's PageSpeed Insights API, which runs Lighthouse in a lab.

```bash
export PSI_API_KEY="your-key"   # optional, raises the daily quota
toolkit speed https://example.com/ https://example.com/services/ --strategy mobile --report speed.md
```

Options:

| Option | Default | What it does |
|---|---|---|
| `--strategy` | `mobile` | `mobile` or `desktop`. Mobile matters most for Saudi audiences. |
| `--delay` | `2.0` | Seconds between API calls. |
| `--report FILE` | none | Save the Markdown report. |

Get a free key from Google Cloud Console (PageSpeed Insights API). Without a key the API still works, with a small daily quota.

The report shows the lab score (out of 100), Largest Contentful Paint (LCP), Cumulative Layout Shift (CLS), and Total Blocking Time (TBT). These numbers come from one test device on a simulated network. They are not what real visitors see. For real visitor data, use the Chrome UX report or Search Console, which are outside v1.

| Rule | Severity | Threshold |
|---|---|---|
| `performance_score_poor` | High | Score below 50 |
| `performance_score_low` | Medium | Score below 90 |
| `lcp_slow` | Medium | LCP over 2.5 s |
| `lcp_poor` | High | LCP over 4 s |
| `cls_high` | Medium | CLS over 0.1 |
| `cls_poor` | High | CLS over 0.25 |
| `tbt_high` | Medium | Total Blocking Time over 200 ms (lab proxy for responsiveness) |

## Command 4: keyword ideas

```bash
toolkit keywords "تتبع المركبات" --lang ar --csv ideas.csv
toolkit keywords "fleet tracking" --lang en
```

This asks Google Autocomplete for suggestions on the seed, and on a set of common modifiers (for Arabic: price, best, company, service, software, how to, in Saudi Arabia, Jeddah). It removes duplicates and prints one row per suggestion, with the modifier that found it.

Important limits:
- Autocomplete is an unofficial endpoint. Google can change or limit it.
- It gives suggestions, not search volumes or rankings. The tool never states a volume. For volumes, use a paid tool such as Semrush or Ubersuggest, or Keyword Planner.
- Google Trends is not in v1. Its Python library is unofficial and breaks often.

## Command 5: phrase overlap across your pages

```bash
toolkit overlap https://example.com/rasid/ https://example.com/tamm/ https://example.com/blog/post-1/
```

This reads the title, description, and H1 of each page, and lists two-word phrases that appear on two or more pages. Overlap is not always a problem, but if two pages target the same phrase they can compete with each other. Check whether each page has a distinct purpose.

Stopwords (for example "في", "من", "the", "and") are ignored. Robots.txt and the request delay apply here too.

## Command 6: reports with a fix list

`audit`, `speed`, and `audit-file` can write an HTML report next to the Markdown output:

```bash
toolkit audit https://example.com/ https://example.com/about/ --html reports/audit.html
toolkit audit-file page.html --url https://example.com/page/ --html reports/page.html
toolkit speed https://example.com/ --html reports/speed.html
```

Every report starts with a short **summary** built from the audit data only: the number of issues, the number of pages, the top rule, and the pages it affects. It uses no AI model and no API key, and every number in it comes from the audit.

The report opens in any browser. It starts with a **fix list**: each rule that fired, ranked by impact (high, then medium, then low), then by effort (low first), then by the number of pages affected. Each row shows the rule, the number of pages, and what to change. The effort values (low, medium, high) are estimates set per rule in `src/seo_toolkit/report.py`. They are not measured, so adjust them if they do not match your site.

## Command 7: the local website

```bash
toolkit serve
```

Open http://127.0.0.1:8000. The site has four forms: Audit, Speed, Keywords and Overlap. It uses the same checks as the commands above.

- It listens on 127.0.0.1 only, so only your computer can reach it. Keep it that way unless you add rate limits and authentication first.
- It accepts http and https addresses only. It refuses private and local addresses, including redirects that lead to them.
- It checks at most 10 URLs per request and waits between requests, as the commands do.
- Speed works best with `PSI_API_KEY` set. Without it, Google often rate-limits requests and the page says so.
- The interface is in English for now.

## Reading the report

Issues are grouped by severity:

| Severity | Meaning | Example |
|---|---|---|
| High | Likely to hurt indexing or search display. Fix first. | Missing title, missing description, noindex |
| Medium | Affects quality or clarity. | Two H1 tags, missing canonical, broken link |
| Low | Small improvement. | Title too short, image without alt text |
| Info | Something to confirm, not an error. | Canonical points to another URL |

Each row names the page, the rule (for example `title_missing`), and the detail.

## Rules reference

| Rule | Severity | Checks |
|---|---|---|
| `title_missing` | High | The page has no `<title>`. |
| `description_missing` | High | The page has no meta description. |
| `noindex` | High | The robots meta tag contains `noindex`. |
| `title_length` | Low | Title is outside 30 to 60 characters. |
| `description_length` | Low | Description is outside 70 to 160 characters. |
| `h1_count` | Medium | The page does not have exactly one `<h1>`. |
| `canonical_missing` | Medium | No canonical link. |
| `canonical_not_absolute` | Medium | Canonical is a relative path. Use the full address. |
| `canonical_differs` | Info | Canonical points to a different URL. |
| `img_alt_missing` | Low | An image has no `alt` attribute. |
| `keyword_stuffing` | Medium | The `--keyword` phrase appears 3 or more times in the title, description or H1. |
| `broken_link` | Medium | An internal link returns an error (only with `--check-links`). |
| `schema_parse_error` | High | A JSON-LD block is not valid JSON (usually a missing comma or brace). |
| `price_not_numeric` | Medium | An Offer price is text, such as a sentence. Use a number, or remove the price and use a "contact us" offer. |
| `faq_empty_answer` | Medium | A FAQPage question has an empty answer. |
| `faq_no_questions` | Medium | A FAQPage has no questions. |
| `organization_multiple_types` | Medium | An Organization has more than one @type, such as GovernmentOrganization and Organization. Use one. |
| `logo_http` | Medium | The logo URL starts with http://. Use https://. |
| `geo_not_numeric` | Medium | Latitude or longitude is text, often with brackets. Use plain numbers. |
| `postal_code_placeholder` | Low | The postal code is a placeholder such as 0000. Use the real code. |

Schema checks run automatically in both `audit-file` and `audit`. They read every `<script type="application/ld+json">` block on the page.

Arabic matching ignores diacritics, unifies alef forms (أ, إ, آ to ا) and ى to ي, and counts "و" attached to a word (for example "ومنشآت").

## Troubleshooting

- **"Skipped (blocked by robots.txt)"**: the site's robots.txt blocks that page for this tool. The tool respects it. Check with the site owner if you need access.
- **"Skipped (status 404)"** or another error: the page could not be fetched. Check the address in a browser.
- **No output from `audit-file`**: make sure the file path is correct and the file is UTF-8.
- **Slow runs**: that is the polite delay. Use `--delay 0` only on your own sites.

## What the tool does not do

- It does not predict rankings or measure traffic. Those need Search Console, which is not part of v1.
- It does not run JavaScript, so content that only appears after scripts run is not checked.
- It does not change any site. It only reads.
