# Case study: auditing taqneen.com

This run used the toolkit on a public Saudi B2B site, taqneen.com, to show what a report looks like on a real site. The pages come from the site's public sitemap. Every number below comes from the tool's output in `examples/taqneen/`.

## Method

1. Read `robots.txt`. It allows all 27 sitemap URLs. Its wildcard rules (`/*.html$`, `/*?`) are covered by tests.
2. Collected the URLs from `page-sitemap.xml` and `category-sitemap.xml`.
3. Ran `toolkit audit` on the list with a 2-second delay between requests.
4. Spot-checked three findings against the live homepage source.

Command used:

```bash
toolkit audit $(cat examples/taqneen/urls.txt) --delay 2 \
  --report examples/taqneen/audit.md --html examples/taqneen/audit.html --csv examples/taqneen/audit.csv
```

## Results

- Pages checked: **26 of 27**. One page returned no response (status 0) and was skipped. The tool reports the skip.
- Issues found: **71**. Seven are high impact.
- Top fix: `description_missing`, on **7 pages**. Those are category and some utility pages. The homepage has a meta description.

Other rules that fired, by number of pages:

| Rule | Pages | What it means |
|---|---|---|
| `logo_http` | 17 | The schema logo URL uses `http://`. |
| `organization_multiple_types` | 17 | The organization schema has more than one `@type`. |
| `postal_code_placeholder` | 17 | The schema uses `0000` as the postal code. |
| `title_length` | 6 | Titles are 17 to 29 characters, below the 30 to 60 range. |
| `description_length` | 5 | Meta descriptions are outside the 70 to 160 range. |
| `h1_count` | 2 | Two pages have no H1. |

The schema rules are site-wide, so the same block appears on 17 pages. Fixing the template fixes all 17 at once.

## Spot checks

Three findings were checked against the live homepage:

- The logo in the Organization schema is `http://taqneen.com/wp-content/uploads/.../Logo_Taqneen.png`. Confirmed.
- The postal code in the schema is `0000`. Confirmed.
- The homepage has one H1 and a meta description. Confirmed, so the homepage is not in the `description_missing` list.

## What did not run

**Speed (PageSpeed Insights) was not measured.** Without an API key, Google returned `429 Too Many Requests` for every page. The tool now says "No pages were measured" in the report instead of "No speed issues found." To measure speed, set `PSI_API_KEY` (see the README) and run `toolkit speed` again. The output is in `examples/taqneen/speed-mobile.md`.

**Keywords and overlap were not run on this site.** Keyword ideas depend on a seed term chosen for the business. Overlap needs a list of pages to compare, and this report uses one list. Both are separate commands in the usage guide.

## Limits of this example

- This is one crawl on one day. The results change when the site changes.
- The counts are page counts, not traffic or ranking impact. The fix list orders by severity, effort and page count, and the effort values are estimates.
- The summary is built from these counts by rules. No AI model wrote it.
