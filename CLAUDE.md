# Project rules for Claude Code

- Work one phase at a time, as defined in docs/PLAN.md. Commit at the end of each phase.
- Write the failing test first, then the code.
- Every audit rule needs a unit test with a fixture HTML page.
- Never invent metrics, scores or search volumes. Report only what the tool measured, and say where each number came from.
- Support Arabic (RTL) text: normalize diacritics and hamza forms before any keyword matching.
- Respect robots.txt and add a delay between requests when crawling.
- No paid API keys in the repo. Read keys from environment variables and document them in the README.
