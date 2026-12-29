"""Product facts.

A fact version is immutable in spirit: retiring or editing bumps the
version and emits an event. Draft and retired facts cannot support a
public claim. The outbox event is how editorial learns, so this service
never imports the editorial module.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.errors import Invariant, NotFound
from release_seo.kernel.ids import new_id
from release_seo.kernel.uow import UnitOfWork

ELIGIBLE = frozenset({"verified"})


@dataclass
class Fact:
    id: str
    tenant_id: str
    title: str
    state: str
    version: int = 1
    source: str = ""


@dataclass
class EvidenceService:
    facts: dict[str, Fact] = field(default_factory=dict)

    def add(
        self,
        tenant_id: str,
        title: str,
        state: str,
        source: str,
        uow: UnitOfWork,
    ) -> Fact:
        if state not in {"draft", "verified", "retired"}:
            raise Invariant("fact_state", "Unknown fact state")
        fact = Fact(
            id=new_id("fact"),
            tenant_id=tenant_id,
            title=title,
            state=state,
            source=source,
        )

        def apply() -> None:
            self.facts[fact.id] = fact

        def revert() -> None:
            self.facts.pop(fact.id, None)

        uow.mutate(apply, revert)
        uow.emit(
            {
                "type": "FactRecorded",
                "tenant_id": tenant_id,
                "fact_id": fact.id,
                "version": fact.version,
                "state": fact.state,
            }
        )
        return fact

    def retire(self, tenant_id: str, fact_id: str, uow: UnitOfWork) -> Fact:
        fact = self.get(tenant_id, fact_id)
        previous_state = fact.state
        previous_version = fact.version

        def apply() -> None:
            fact.state = "retired"
            fact.version = previous_version + 1

        def revert() -> None:
            fact.state = previous_state
            fact.version = previous_version

        uow.mutate(apply, revert)
        uow.emit(
            {
                "type": "FactRetired",
                "tenant_id": tenant_id,
                "fact_id": fact.id,
                "version": previous_version + 1,
            }
        )
        return fact

    def get(self, tenant_id: str, fact_id: str) -> Fact:
        fact = self.facts.get(fact_id)
        if fact is None or fact.tenant_id != tenant_id:
            raise NotFound("Fact not found")
        return fact

    def assert_supports(self, tenant_id: str, fact_id: str, version: int) -> Fact:
        fact = self.get(tenant_id, fact_id)
        if fact.version != version or fact.state not in ELIGIBLE:
            raise Invariant(
                "stale_evidence",
                f"Fact {fact.title} is {fact.state} at version {fact.version}",
            )
        return fact
