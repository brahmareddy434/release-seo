"""Walk the first build ticket and print the trace.

    python -m release_seo

Connect a sandbox site, approve one verified fact, publish one paragraph,
and show that a second tenant cannot read it.
"""

from __future__ import annotations

from release_seo.kernel.tracing import iter_tree
from release_seo.kernel.uow import transaction
from release_seo.services.delivery import PauseSwitch, WordPressConnector, DeliveryService
from release_seo.services.editorial import Claim
from release_seo.services.gateway import Platform


def main() -> None:
    platform = Platform()
    platform.bind_delivery(
        DeliveryService(connector=WordPressConnector(), pause=PauseSwitch())
    )
    owner = "user_founder"
    other = "user_other"
    tenant = platform.identity.create_tenant("Meridian Ledger", owner)
    stranger = platform.identity.create_tenant("Other Works", other)
    site = platform.sites.register(
        tenant.id, "ledger.example", "en-IN", "Book a demo"
    )
    platform.sites.verify(tenant.id, site.id)

    with transaction(platform.outbox) as uow:
        fact = platform.evidence.add(
            tenant.id,
            "Split a receipt across two sites",
            "verified",
            "Owner-approved walkthrough, ledger guide",
            uow,
        )
        article = platform.editorial.create(
            tenant.id,
            site.id,
            "How to track one contractor’s balance across two sites",
            "guides/contractor-site-balances",
            "Record two allocations against the same payment reference.",
            [Claim(fact.id, fact.version, "Allocations share one payment reference.")],
            uow,
        )
    with transaction(platform.outbox) as uow:
        platform.editorial.mark_checked(tenant.id, article.id, uow)
        platform.editorial.approve(tenant.id, article.id, article.body_hash, uow)

    result = platform.publish(tenant.id, owner, article.id, "op_demo_1")
    hidden = platform.editorial.by_slug(stranger.id, article.slug)

    print("Release SEO  ·  publication saga")
    print(f"tenant        {tenant.id}  {tenant.name}")
    print(f"article       {article.slug}")
    print(f"state         {result['state']}")
    print(f"live          {result['live']}   indexed {result['indexed']}")
    print(f"remote        {result['remote_id']}")
    print(f"other tenant  sees {len(hidden)} article(s) with this slug")
    print()
    print("trace")
    for depth, span in iter_tree(platform.tracer.spans):
        if span.name == "remote":
            continue
        print(f"{'  ' * depth}{span.service:12} {span.name}  {span.status}")


if __name__ == "__main__":
    main()
