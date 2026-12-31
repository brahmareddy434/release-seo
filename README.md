# Release SEO • Search lab

A single-operator, local Python application for repeatable technical SEO checks, Google Search Console reporting and sampled AI search visibility. This branch adds a standalone runner to the original pilot. The original React and Python service examples remain separate. No Node install, cloud database, paid service or API key is needed for the offline demo.

## Run on Windows

Install Python 3.10 or newer and Git. In Command Prompt, from a directory where you want a fresh copy, run

```bat
git clone --branch feature/ai-seo-automation --single-branch https://github.com/brahmareddy434/release-seo.git release-seo-lab
cd release-seo-lab
py -3 -m unittest -v test_seo
py -3 seo.py
```

On Linux and macOS substitute `python3` for `py -3`. Run commands from the repository root. Open [the local dashboard](http://127.0.0.1:8090/) and choose **Explore sample site**. Expect 3 of 4 discovered pages reviewed, a broken link, a product page and a docs page. Review Overview, Pages, Google search, Bot access, AI visibility and Drafts. Export JSON to keep the evidence. No paid calls are made in demo mode.

Use Ctrl+C to stop. Use `py -3 seo.py --port 8091` if the default port is busy. Run only one instance. SQLite is built into Python. Reports and daily jobs are stored outside the repo in `%USERPROFILE%\.release-seo\reports.sqlite3`. Stop the app before backing up that directory. Treat reports and exports as private. No automatic retention policy is configured.

## Test your own site

1. Choose **Scan a public site**. Enter a final, public HTTPS URL on a site you have permission to crawl, your brand and a public unbranded search topic. Use the canonical host. Start with 5 pages.
2. Confirm permission. Leave optional services off for the first scan. Review discovered versus reviewed counts, skipped pages, rules, HTTP errors and page recommendations. Fix the source content in your own CMS or repository. Re-run with the same URL and page limit to compare observed issues. Unobserved URLs do not count as fixes.
3. For automation check **Repeat daily** before running. A successful scan creates or replaces one job per origin. Leave the process running. Due jobs are checked every 45 seconds. Stop a schedule with **Stop schedule**. Unchecking the box for a one-off scan does not cancel a prior schedule. Failed scheduled scans log to the terminal and wait until the next day.
4. Paid services are optional. A scheduled job retains your selections. Provider prices, availability and tool permissions depend on the account. Disable a schedule before changing keys or testing paid settings. A global local limit of 12 attempts per UTC day is not a currency limit.

## Configure optional services

Create a private file named `.env` next to `seo.py`, save it and restart. Do not commit or share it. Keep only the settings you use. Environment variables take precedence. The names below are empty intentionally.

```dotenv
OPENAI_API_KEY=
OPENAI_MODEL=
ANTHROPIC_API_KEY=
ANTHROPIC_MODEL=
XAI_API_KEY=
XAI_MODEL=
GSC_SITE=
GSC_ACCESS_TOKEN=
GSC_CLIENT_ID=
GSC_CLIENT_SECRET=
GSC_REFRESH_TOKEN=
```

- For drafts choose a supported OpenAI Responses model. The draft request sends selected metadata and findings from up to eight reviewed pages. Outputs require human verification. Draft URLs must match submitted evidence. There is no live publishing.
- For AI visibility choose an API model that supports the provider's web search tool. The app sends two English questions based on the topic per selected provider. It does not insert the target brand into those prompts. Inspect each response and its citations. The app measures mentions and hostname-matched citations only among answers with usable sources. Missing providers and failures do not count as zero. API samples cannot predict all personalized ChatGPT, Claude or Grok answers.
- For Google, enable the Search Console API for your Google Cloud project. Use an account with access to the verified property and OAuth scope `https://www.googleapis.com/auth/webmasters.readonly`. Set GSC_SITE to the exact origin including its trailing slash or `sc-domain:example.com` matching the scanned hostname. Use a valid short-lived access token for a one-off check. For scheduled refresh, omit GSC_ACCESS_TOKEN and provide client ID, client secret and an authorized refresh token instead. This tool does not implement interactive Google authorization. Select the Search Console option on the form. The report compares two 28-day periods ending four days before today and lists up to 25 top pages and queries. Domain property figures can include other hosts.

## Scope and verification

The checklist score does not predict rankings. The scanner checks server HTML and the first 500 discovered URLs with a maximum of 50 page requests per run, plus robots.txt and a simple sitemap.xml URL set. It excludes query strings and common sensitive routes, skips redirects, and does not render JavaScript, traverse sitemap indexes or inspect authenticated or native-app screens. The robots check is an estimate for common patterns. Always review sensitive paths yourself. Keep the tool on a trusted local computer. There is no multi-user authentication, production deployment, distributed scheduler or live site mutation.

Tests use local fixtures and simulated API responses. Before relying on real data validate one owned site and each authorized provider separately. No consumer search position or AI citation is guaranteed.

[Search Analytics](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) · [OpenAI search](https://developers.openai.com/api/docs/guides/tools-web-search) · [Claude search](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool) · [Grok search](https://docs.grok.com/developers/tools/web-search)

---

## Original repository pilot

# Release SEO

Public product repository for the Release SEO pilot.

Turn verified product changes into useful articles. Catch a broken demo path
after a release. Show which pages lead to qualified enquiries.

```
React/     Owner console. Today, articles, site checks, results, operations, settings.
Python/    Services. Identity, sites, evidence, editorial, delivery, monitoring, billing, gateway.
```

The console enforces the same publication rules as the services: a revision
must be approved, evidence must still be current, pause blocks the write, and
the same revision is not posted twice. Live and indexed are separate.

Illustrative workspace only. No customer site, analytics or CMS is connected.
Prices in the product guide are planning assumptions.

## Python

```bash
cd Python
PYTHONPATH=. python -m unittest discover -s tests -v
PYTHONPATH=. python -m release_seo
```

Python 3.10 or newer. No third-party packages.

## React

The console is a React 19 application using TanStack Router, Zustand and
Recharts. `React/src` is the owner-console source. It expects the app shell
(`@/` path alias, router file routes, Tailwind v4 tokens in `src/styles.css`).

## Layout after clone

```bash
git clone https://github.com/brahmareddy434/release-seo.git D:\Project\repos\release-seo
```

That creates `D:\Project\repos\release-seo\React` and `D:\Project\repos\release-seo\Python`.
