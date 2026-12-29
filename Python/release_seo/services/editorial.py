"""Articles and the publication state machine.

Content edits always create a new revision and drop the approval. The
server is the only writer of state. A dependency on a fact version is
stored on the claim so a retired fact can stale the exact sentences.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.errors import Conflict, Invariant, NotFound
from release_seo.kernel.ids import content_hash, new_id
from release_seo.kernel.uow import UnitOfWork
from release_seo.services.evidence import EvidenceService

TRANSITIONS = {
    "draft": {"checked", "blocked"},
    "checked": {"approved", "draft", "blocked"},
    "approved": {"scheduled", "draft", "blocked"},
    "scheduled": {"publishing", "draft", "blocked"},
    "publishing": {"verifying", "uncertain", "failed"},
    "verifying": {"live", "failed"},
    "uncertain": set(),
    "blocked": {"draft"},
    "failed": {"draft"},
    "live": {"draft"},
    "restored": {"draft"},
}


@dataclass
class Claim:
    fact_id: str
    fact_version: int
    text: str


@dataclass
class Article:
    id: str
    tenant_id: str
    site_id: str
    title: str
    slug: str
    body: str
    body_hash: str
    revision: int
    state: str
    claims: list[Claim]
    locale: str = "en-IN"
    approved_hash: str | None = None
    blocked_reason: str = ""


@dataclass
class EditorialService:
    evidence: EvidenceService
    articles: dict[str, Article] = field(default_factory=dict)

    def create(
        self,
        tenant_id: str,
        site_id: str,
        title: str,
        slug: str,
        body: str,
        claims: list[Claim],
        uow: UnitOfWork,
    ) -> Article:
        article = Article(
            id=new_id("art"),
            tenant_id=tenant_id,
            site_id=site_id,
            title=title,
            slug=slug,
            body=body,
            body_hash=content_hash(body),
            revision=1,
            state="draft",
            claims=list(claims),
        )

        def apply() -> None:
            self.articles[article.id] = article

        def revert() -> None:
            self.articles.pop(article.id, None)

        uow.mutate(apply, revert)
        return article

    def get(self, tenant_id: str, article_id: str) -> Article:
        article = self.articles.get(article_id)
        if article is None or article.tenant_id != tenant_id:
            raise NotFound("Article not found")
        return article

    def by_slug(self, tenant_id: str, slug: str) -> list[Article]:
        return [
            article
            for article in self.articles.values()
            if article.tenant_id == tenant_id and article.slug == slug
        ]

    def edit(self, tenant_id: str, article_id: str, body: str, uow: UnitOfWork) -> Article:
        article = self.get(tenant_id, article_id)
        previous = (
            article.body,
            article.body_hash,
            article.revision,
            article.state,
            article.approved_hash,
            article.blocked_reason,
        )

        def apply() -> None:
            article.body = body
            article.body_hash = content_hash(body)
            article.revision += 1
            article.state = "draft"
            article.approved_hash = None
            article.blocked_reason = ""

        def revert() -> None:
            (
                article.body,
                article.body_hash,
                article.revision,
                article.state,
                article.approved_hash,
                article.blocked_reason,
            ) = previous

        uow.mutate(apply, revert)
        uow.emit(
            {
                "type": "RevisionCreated",
                "tenant_id": tenant_id,
                "article_id": article.id,
                "revision": article.revision,
                "body_hash": article.body_hash,
            }
        )
        return article

    def mark_checked(self, tenant_id: str, article_id: str, uow: UnitOfWork) -> Article:
        article = self.get(tenant_id, article_id)
        for claim in article.claims:
            self.evidence.assert_supports(tenant_id, claim.fact_id, claim.fact_version)
        return self._transition(article, "checked", uow)

    def approve(
        self, tenant_id: str, article_id: str, expected_hash: str, uow: UnitOfWork
    ) -> Article:
        article = self.get(tenant_id, article_id)
        if article.body_hash != expected_hash:
            raise Conflict(
                "revision_changed",
                "Approval does not match the current revision",
            )
        for claim in article.claims:
            self.evidence.assert_supports(tenant_id, claim.fact_id, claim.fact_version)
        self._transition(article, "approved", uow)
        article.approved_hash = expected_hash
        return article

    def schedule(self, tenant_id: str, article_id: str, uow: UnitOfWork) -> Article:
        article = self.get(tenant_id, article_id)
        if article.approved_hash != article.body_hash:
            raise Conflict("approval_stale", "Schedule requires the approved hash")
        return self._transition(article, "scheduled", uow)

    def on_fact_retired(self, event: dict) -> None:
        """Idempotent outbox consumer. Safe to deliver more than once."""
        tenant_id = event["tenant_id"]
        fact_id = event["fact_id"]
        for article in list(self.articles.values()):
            if article.tenant_id != tenant_id:
                continue
            hit = [claim.text for claim in article.claims if claim.fact_id == fact_id]
            if not hit or article.state in {"blocked", "draft"}:
                continue
            article.state = "blocked"
            article.approved_hash = None
            article.blocked_reason = "Evidence retired: " + " ".join(hit)

    def enter_publishing(self, tenant_id: str, article_id: str, uow: UnitOfWork) -> Article:
        return self._transition(self.get(tenant_id, article_id), "publishing", uow)

    def enter(self, tenant_id: str, article_id: str, state: str, uow: UnitOfWork) -> Article:
        return self._transition(self.get(tenant_id, article_id), state, uow)

    def _transition(self, article: Article, target: str, uow: UnitOfWork) -> Article:
        allowed = TRANSITIONS.get(article.state, set())
        if target not in allowed:
            raise Invariant(
                "illegal_transition",
                f"Cannot move {article.state} to {target}",
            )
        previous = article.state

        def apply() -> None:
            article.state = target

        def revert() -> None:
            article.state = previous

        uow.mutate(apply, revert)
        uow.emit(
            {
                "type": "ArticleStateChanged",
                "tenant_id": article.tenant_id,
                "article_id": article.id,
                "from": previous,
                "to": target,
            }
        )
        return article
