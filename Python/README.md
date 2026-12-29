# Release SEO

Product-aware publishing for software teams. Verified product changes become
articles. Release checks catch a broken demo path. The owner sees which
pages lead to qualified enquiries.

This repository is the platform: Python services with a hard boundary
between product rules and adapters. The owner console that sits on top is
the React application (Today, Articles, Site checks, Results, Settings).

Working name only. Prices, screens and the steel-billing article in the
product guide are illustrative.

## Services

| Service | Owns | Does not own |
| --- | --- | --- |
| Identity | Tenant, membership, role checks | Content |
| Sites | Verified host, locale, scan/write policy | HTML |
| Evidence | Fact versions and eligibility | Article prose |
| Editorial | Revisions, claims, publication state | CMS credentials |
| Delivery | One publication per operation key, connector port | Approval rules |
| Monitoring | Findings keyed by page + rule | Fixes |
| Billing | Reserve, settle once, release the rest | Pricing pages |
| Gateway | Saga and trace propagation | Domain rules |

Editorial stores a fact id and version. It never writes the evidence tables.
Delivery reads an approved hash. The model never receives a CMS token.

## Design rules

**SOLID.** Each service is one reason to change. Connectors are a port
(`CmsConnector`); WordPress and export are adapters. `SitePolicy` is a
strategy selected per site. The gateway depends on services, not the other
way round.

**State machine.** `draft → checked → approved → scheduled → publishing →
verifying → live`, plus `blocked`, `uncertain`, `failed` and `restored`.
Only the service moves state. An edit creates a new revision and drops the
approval.

**Data consistency.** Inside a service, a unit of work commits rows and
outbox events together or rolls both back. Across services, `FactRetired`
is delivered at least once and the editorial handler is idempotent: a
scheduled article that cites the fact becomes `blocked`. Publishing uses a
stable operation key. A lost CMS response is reconciled by that key.
Redelivery does not create a second post. The same key with a different
body is a conflict. Pause is checked again at the write, including when
other dependencies are down.

**Distributed tracing.** One W3C `traceparent` covers the saga. Gateway,
editorial, delivery, billing and monitoring spans share a trace id.

**Tenancy.** Every read is scoped by the tenant on the membership. A second
tenant with the same slug gets nothing. Missing and forbidden resources
both surface as not-found on cross-tenant reads.

## Run

```bash
cd Python
python -m release_seo
python -m unittest discover -s tests -v
```

From the repository root the import root is `platform/`:

```bash
PYTHONPATH=. python -m unittest discover -s tests -v
PYTHONPATH=. python -m release_seo
```

No third-party packages are required.

## First ticket the demo runs

1. Open a tenant and a verified site.
2. Approve one verified product fact.
3. Publish one paragraph through the saga.
4. Prove a second tenant cannot read that article.

Live and indexed are different results. An export is never reported as live.
