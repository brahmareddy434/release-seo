"""Composition root and the publication saga.

The gateway is the only object that knows every service. It propagates
one trace across reserve, publish, verify, meter and monitor. It does
not contain product rules those services already own.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.tracing import Tracer
from release_seo.kernel.uow import OutboxDispatcher, transaction
from release_seo.services.billing import BillingService
from release_seo.services.delivery import DeliveryService
from release_seo.services.editorial import EditorialService
from release_seo.services.evidence import EvidenceService
from release_seo.services.identity import IdentityService
from release_seo.services.monitoring import MonitoringService
from release_seo.services.sites import SiteService


@dataclass
class Platform:
    tracer: Tracer = field(default_factory=Tracer)
    outbox: list[dict] = field(default_factory=list)
    identity: IdentityService = field(default_factory=IdentityService)
    sites: SiteService = field(default_factory=SiteService)
    evidence: EvidenceService = field(default_factory=EvidenceService)
    editorial: EditorialService = field(init=False)
    delivery: DeliveryService = field(init=False)
    monitoring: MonitoringService = field(default_factory=MonitoringService)
    billing: BillingService = field(default_factory=BillingService)
    dispatcher: OutboxDispatcher = field(init=False)

    def __post_init__(self) -> None:
        self.editorial = EditorialService(evidence=self.evidence)
        # Delivery is attached by the caller so tests can choose a connector.
        self.dispatcher = OutboxDispatcher(
            self.outbox,
            {"FactRetired": self.editorial.on_fact_retired},
        )

    def bind_delivery(self, delivery: DeliveryService) -> None:
        self.delivery = delivery

    def retire_fact(self, tenant_id: str, fact_id: str):
        with self.tracer.scope("evidence.retire", "evidence", {"fact_id": fact_id}):
            with transaction(self.outbox) as uow:
                fact = self.evidence.retire(tenant_id, fact_id, uow)
        self.dispatcher.drain()
        return fact

    def publish(self, tenant_id: str, actor_id: str, article_id: str, operation_key: str) -> dict:
        self.identity.require(tenant_id, actor_id, {"owner", "reviewer"})
        article = self.editorial.get(tenant_id, article_id)
        self.sites.get(tenant_id, article.site_id)
        with self.tracer.scope(
            "publication.saga",
            "gateway",
            {"article_id": article_id, "operation_key": operation_key},
        ) as saga:
            with self.tracer.scope("editorial.reserve", "editorial"):
                with transaction(self.outbox) as uow:
                    if article.state == "approved":
                        self.editorial.schedule(tenant_id, article_id, uow)
                    self.editorial.enter_publishing(tenant_id, article_id, uow)
            with self.tracer.scope("billing.reserve", "billing"):
                self.billing.reserve(tenant_id, operation_key, units=1)
            with self.tracer.scope("delivery.publish", "delivery"):
                with transaction(self.outbox) as uow:
                    record = self.delivery.publish_once(
                        tenant_id,
                        article.site_id,
                        operation_key,
                        article.body_hash,
                        article.title,
                        article.body,
                        uow,
                    )
            with self.tracer.scope("delivery.verify", "delivery"):
                verification = self.delivery.verify(record["remote_id"])
            with self.tracer.scope("editorial.record", "editorial"):
                target = "live" if verification.get("live") else "verifying"
                # Export connector is not live. Leave the article verifying,
                # never claim a file download is a public URL.
                if verification.get("live"):
                    with transaction(self.outbox) as uow:
                        self.editorial.enter(tenant_id, article_id, "verifying", uow)
                        self.editorial.enter(tenant_id, article_id, "live", uow)
                else:
                    with transaction(self.outbox) as uow:
                        self.editorial.enter(tenant_id, article_id, "verifying", uow)
            with self.tracer.scope("billing.settle", "billing"):
                self.billing.settle(tenant_id, operation_key, used=1)
            with self.tracer.scope("monitoring.note", "monitoring"):
                if verification.get("live"):
                    self.monitoring.observe(
                        tenant_id,
                        article.site_id,
                        verification.get("url") or article.slug,
                        "publication_live",
                        "info",
                        "Page is live. Indexing is a separate, later signal.",
                    )
            saga.attributes["indexed"] = bool(verification.get("indexed"))
            saga.attributes["live"] = bool(verification.get("live"))
        self.dispatcher.drain()
        return {
            "article_id": article_id,
            "state": self.editorial.get(tenant_id, article_id).state,
            "remote_id": record["remote_id"],
            "live": bool(verification.get("live")),
            "indexed": bool(verification.get("indexed")),
            "url": verification.get("url") or "",
            "trace_id": saga.trace_id,
        }
