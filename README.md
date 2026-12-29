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
