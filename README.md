# Release SEO | Multi-tenant workspace

This branch adds a local, single-server workspace for separate customer accounts, website verification, technical SEO, read-only Google reporting, optional AI recommendations and search samples. The original React and Python pilot folders are independent. The workspace uses Python 3.10+ with the standard library and SQLite. It requires neither npm nor a separate database server.

**Deployment boundary.** Run only on your trusted machine for testing. The server listens on 127.0.0.1. Do not expose it through a tunnel, public interface or reverse proxy. It has local accounts but no production identity provider, verified email, account recovery, MFA, HTTPS termination, distributed workers or tested multi-host storage.

## Windows setup

For an existing clone, stop the previous server with Ctrl+C. Keep the existing .env private and back up the stopped installation's %USERPROFILE%\.release-seo folder. In the repository root, run

```bat
git status
git switch feature/ai-seo-automation
git pull --ff-only origin feature/ai-seo-automation
py -3 -m unittest -v test_seo
py -3 seo.py
```

If you have local source edits, preserve them before switching. Do not overwrite your .env. For a fresh clone use

```bat
git clone --branch feature/ai-seo-automation --single-branch https://github.com/brahmareddy434/release-seo.git release-seo-lab
cd release-seo-lab
py -3 -m unittest -v test_seo
py -3 seo.py
```

On Linux or macOS use python3 instead of py -3. Open [Release SEO](http://127.0.0.1:8090/). Use --port 8091 if needed. Run only one instance. Use Ctrl+C to stop.

### First sign-in

1. Select **Create account or join a team**. Enter an organization, email and a unique password of at least 12 characters. Leave the invitation blank to create your own workspace. A new owner never inherits another customer's reports or keys.
2. Click **Explore sample site**. This offline sample uses no API credits. Review Overview, Pages, Action plan, Google search, Bot access, AI visibility, Drafts and Ask AI. Sample mode does not call providers.
3. Under **Settings**, save your brand, an unbranded topic, market, language, audience, goal, IANA time zone, page limit and optional path exclusions. Choose only those paid services you intend to use. Saving settings pauses existing daily schedules so the owner can confirm new settings.
4. Under **New scan**, enter the exact public HTTPS URL you control. Generate the verification instructions and place the downloaded file at the displayed /.well-known/release-seo.txt address. It must respond directly with HTTP 200 and the matching text. Do not publish your .env or API keys. Leave the verification file in place for rescans. Only scan public content you are authorized to assess.
5. Verify and run. Use **Action plan** to prioritize changes. Review drafts and their source URLs. Decisions are recorded for the report. No live site is modified. Make editorial changes in your CMS, then scan the same starting URL with matching configuration to review differences. Export reports as private JSON.
6. Choose a daily scan only when the settings and API costs are understood. Each successful scheduled setup records the next run 24 hours later for that origin. The server checks due jobs approximately every 45 seconds while running. A failed scheduled scan is logged in Audit. Use **Schedules** to stop jobs. A manual one-off run does not cancel an existing schedule.

### Accounts and tenant storage

Each new organization receives a random workspace ID. Team members join with a single-use invitation from an owner that expires in 24 hours. Share codes privately. One email is associated with one workspace. Owners manage settings, connections, reviews, schedules and access. Editors can verify sites and run unconnected manual scans. Viewers have read and export access. Removal invalidates member sessions. Sessions expire after eight hours. Registration does not verify email ownership. Do not use real customer data in this evaluation environment.

Account and audit records are in ~/.release-seo/accounts.sqlite3. Reports, job state, decisions and API usage are stored separately under ~/.release-seo/tenants/WORKSPACE_ID/reports.sqlite3. On Windows ~ means %USERPROFILE%. Existing single-user reports.sqlite3 is left untouched. Its historical reports do not appear in new accounts and its old jobs are not resumed. Back up the full folder with the app stopped. Keep the OS account and backups private.

### Reuse your existing .env

Registration does not grant access to the root .env. After registering, stop the server and run the following once for your own account, replacing the example email. Confirm it is your account before granting access.

```bat
py -3 seo.py --link-owner you@example.com
py -3 seo.py
```

The command links the root .env to exactly one owner workspace. It does not import old reports or copy secrets to customers. For every other workspace the server operator creates a separate .env at the exact path shown in Settings, under ~/.release-seo/tenants/WORKSPACE_ID/.env. Keep keys outside Git. Restart after editing credentials. Configure only the desired providers.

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

**AI controls.** Configure an API model that supports the selected tool. Enabling AI insights requests a prioritized fix plan and enables owner-only Ask AI. Metadata drafts use a separate request. Each search provider samples two unbranded questions. API limits are per workspace per UTC day, shared by all scheduled and manual runs. Set the limit to zero to prevent model calls. This is an attempt limit, not a financial ceiling. Tool fees may apply. Server configuration status only checks presence. Provider errors and missing evidence are not counted as zero mentions. OpenAI receives selected public page summaries for enabled features. Avoid private information in prompts. A citation must match a supplied URL for Ask AI. Review answers for accuracy.

**Google.** Enable the Search Console API. Supply the read-only scope https://www.googleapis.com/auth/webmasters.readonly and a property the credential is authorized to read. Set GSC_SITE to the exact origin with a trailing slash or sc-domain:hostname matching the scanned hostname. Use a short-lived access token or omit it and configure the OAuth client ID, client secret and refresh token. Interactive Google authorization is not implemented. The report shows two 28-day windows and top 25 queries and pages. Domain property data can include other hosts. Keep Google disabled until the credentials match.

### Measurement limits

The scanner checks public HTTPS server HTML, a simple sitemap.xml and common robots directives. It skips redirects, parameterized URLs, login and internal paths including /app and /wiki. It does not render JavaScript, crawl native app screens, guarantee full site coverage or measure Core Web Vitals. It discovers up to 500 URLs and inspects up to 50 pages per run. Page templates and suggested priorities are heuristics. Readiness measures technical checks only. API samples cannot guarantee search rankings, indexing or inclusion in any consumer chat. No automated publication is performed.

[Google Search Console](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) · [OpenAI](https://developers.openai.com/api/docs/guides/tools-web-search) · [Claude](https://platform.claude.com/docs/en/agents-and-tools/tool-use/web-search-tool) · [Grok](https://docs.grok.com/developers/tools/web-search)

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
