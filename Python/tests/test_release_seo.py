"""Acceptance tests for isolation, approval, retries, outbox and tracing."""

from __future__ import annotations

import unittest

from release_seo.kernel.errors import Conflict, Forbidden, Invariant, NotFound
from release_seo.kernel.uow import transaction
from release_seo.services.delivery import (
    DeliveryService,
    ExportConnector,
    PauseSwitch,
    ResponseLost,
    WordPressConnector,
)
from release_seo.services.editorial import Claim
from release_seo.services.gateway import Platform
from release_seo.services.sites import SitePolicy


def _workspace(timeout: bool = False, connector: str = "wordpress"):
    platform = Platform()
    if connector == "export":
        cms = ExportConnector()
    else:
        cms = WordPressConnector(timeout_after_write=timeout)
    pause = PauseSwitch()
    platform.bind_delivery(DeliveryService(connector=cms, pause=pause))
    tenant = platform.identity.create_tenant("Meridian Ledger", "owner_a")
    other = platform.identity.create_tenant("Northwind Tools", "owner_b")
    site = platform.sites.register(tenant.id, "ledger.example", "en-IN", "Demo")
    platform.sites.verify(tenant.id, site.id)
    with transaction(platform.outbox) as uow:
        fact = platform.evidence.add(
            tenant.id,
            "Site balances",
            "verified",
            "Walkthrough",
            uow,
        )
        article = platform.editorial.create(
            tenant.id,
            site.id,
            "Balances across two sites",
            "guides/contractor-site-balances",
            "Allocate the receipt.",
            [Claim(fact.id, fact.version, "Two allocations, one reference.")],
            uow,
        )
    with transaction(platform.outbox) as uow:
        platform.editorial.mark_checked(tenant.id, article.id, uow)
        platform.editorial.approve(tenant.id, article.id, article.body_hash, uow)
        platform.editorial.schedule(tenant.id, article.id, uow)
    return platform, tenant, other, site, fact, article, cms, pause


class IsolationTests(unittest.TestCase):
    def test_same_slug_is_invisible_across_tenants(self) -> None:
        platform, tenant, other, _site, _fact, article, _cms, _pause = _workspace()
        self.assertEqual(len(platform.editorial.by_slug(tenant.id, article.slug)), 1)
        self.assertEqual(len(platform.editorial.by_slug(other.id, article.slug)), 0)
        with self.assertRaises(NotFound):
            platform.editorial.get(other.id, article.id)
        with self.assertRaises(NotFound):
            platform.evidence.get(other.id, _fact.id)

    def test_editor_cannot_publish(self) -> None:
        platform, tenant, _other, _site, _fact, article, _cms, _pause = _workspace()
        platform.identity.add_member(tenant.id, "owner_a", "editor_1", "editor")
        with self.assertRaises(Forbidden):
            platform.publish(tenant.id, "editor_1", article.id, "op_editor")


class ApprovalTests(unittest.TestCase):
    def test_edit_after_approval_requires_reapproval(self) -> None:
        platform, tenant, _o, _s, _f, article, _c, _p = _workspace()
        with transaction(platform.outbox) as uow:
            platform.editorial.edit(tenant.id, article.id, "Allocate carefully.", uow)
        self.assertEqual(article.state, "draft")
        self.assertIsNone(article.approved_hash)
        with self.assertRaises(Invariant):
            platform.publish(tenant.id, "owner_a", article.id, "op_stale")

    def test_retired_fact_blocks_scheduled_article(self) -> None:
        platform, tenant, _o, _s, fact, article, _c, _p = _workspace()
        self.assertEqual(article.state, "scheduled")
        platform.retire_fact(tenant.id, fact.id)
        self.assertEqual(article.state, "blocked")
        self.assertIn("Evidence retired", article.blocked_reason)
        with self.assertRaises(Invariant):
            platform.publish(tenant.id, "owner_a", article.id, "op_blocked")

    def test_rollback_does_not_publish_the_outbox_event(self) -> None:
        platform, tenant, _o, _s, fact, article, _c, _p = _workspace()
        before = len(platform.outbox)
        with self.assertRaises(RuntimeError):
            with transaction(platform.outbox) as uow:
                platform.evidence.retire(tenant.id, fact.id, uow)
                raise RuntimeError("database failed")
        self.assertEqual(len(platform.outbox), before)
        self.assertEqual(fact.state, "verified")
        self.assertEqual(article.state, "scheduled")


class DeliveryTests(unittest.TestCase):
    def test_timeout_and_redelivery_write_once(self) -> None:
        platform, tenant, _o, site, _f, article, cms, _p = _workspace(timeout=True)
        key = "op_retry"
        with self.assertRaises(ResponseLost):
            with transaction(platform.outbox) as uow:
                platform.delivery.publish_once(
                    tenant.id,
                    site.id,
                    key,
                    article.body_hash,
                    article.title,
                    article.body,
                    uow,
                )
        for _ in range(3):
            with transaction(platform.outbox) as uow:
                platform.delivery.publish_once(
                    tenant.id,
                    site.id,
                    key,
                    article.body_hash,
                    article.title,
                    article.body,
                    uow,
                )
        self.assertEqual(cms.write_count, 1)
        self.assertEqual(len(cms.posts), 1)

    def test_same_key_different_body_conflicts(self) -> None:
        platform, tenant, _o, site, _f, article, _c, _p = _workspace()
        with transaction(platform.outbox) as uow:
            platform.delivery.publish_once(
                tenant.id,
                site.id,
                "op_body",
                article.body_hash,
                article.title,
                article.body,
                uow,
            )
        with self.assertRaises(Conflict):
            with transaction(platform.outbox) as uow:
                platform.delivery.publish_once(
                    tenant.id,
                    site.id,
                    "op_body",
                    "different-hash",
                    article.title,
                    "other",
                    uow,
                )

    def test_pause_blocks_the_write(self) -> None:
        platform, tenant, _o, site, _f, article, cms, pause = _workspace()
        pause.global_pause = True
        with self.assertRaises(Forbidden):
            with transaction(platform.outbox) as uow:
                platform.delivery.publish_once(
                    tenant.id,
                    site.id,
                    "op_paused",
                    article.body_hash,
                    article.title,
                    article.body,
                    uow,
                )
        self.assertEqual(cms.write_count, 0)

    def test_export_is_not_reported_live(self) -> None:
        platform, tenant, _o, _s, _f, article, _c, _p = _workspace(connector="export")
        result = platform.publish(tenant.id, "owner_a", article.id, "op_export")
        self.assertFalse(result["live"])
        self.assertNotEqual(result["state"], "live")


class SagaTests(unittest.TestCase):
    def test_publish_traces_every_service_and_stays_unindexed(self) -> None:
        platform, tenant, _o, _s, _f, article, cms, _p = _workspace()
        result = platform.publish(tenant.id, "owner_a", article.id, "op_live")
        self.assertTrue(result["live"])
        self.assertFalse(result["indexed"])
        self.assertEqual(result["state"], "live")
        self.assertEqual(cms.write_count, 1)
        services = {span.service for span in platform.tracer.spans}
        self.assertTrue(
            {"gateway", "editorial", "delivery", "billing", "monitoring"} <= services
        )
        trace_ids = {span.trace_id for span in platform.tracer.spans}
        self.assertEqual(len(trace_ids), 1)

    def test_billing_settles_once(self) -> None:
        platform, tenant, _o, _s, _f, article, _c, _p = _workspace()
        platform.publish(tenant.id, "owner_a", article.id, "op_bill")
        platform.billing.settle(tenant.id, "op_bill", 1)
        self.assertEqual(platform.billing.settled_total[tenant.id], 1)

    def test_private_host_is_rejected(self) -> None:
        policy = SitePolicy(allowed_hosts=frozenset({"ledger.example"}))
        with self.assertRaises(Forbidden):
            policy.assert_public("http://169.254.169.254/latest")
        with self.assertRaises(Forbidden):
            policy.assert_public("https://localhost/admin")


if __name__ == "__main__":
    unittest.main()
