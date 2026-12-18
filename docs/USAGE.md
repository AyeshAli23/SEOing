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
