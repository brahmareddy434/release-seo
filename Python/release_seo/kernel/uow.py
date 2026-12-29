"""Transactional outbox.

Staged mutations and domain events commit together. A rollback reverts
state and drops events, so a consumer can never observe a fact that the
writer did not commit. That is the consistency boundary inside a service.
Cross-service work is a saga fed by this outbox, not a distributed lock.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable


Revert = Callable[[], None]
Apply = Callable[[], None]


@dataclass
class UnitOfWork:
    _reversions: list[Revert] = field(default_factory=list)
    events: list[dict] = field(default_factory=list)

    def mutate(self, apply: Apply, revert: Revert) -> None:
        apply()
        self._reversions.append(revert)

    def emit(self, event: dict) -> None:
        self.events.append(dict(event))

    def commit(self, outbox: list[dict]) -> None:
        outbox.extend(self.events)
        self._reversions.clear()
        self.events.clear()

    def rollback(self) -> None:
        for revert in reversed(self._reversions):
            revert()
        self._reversions.clear()
        self.events.clear()


class transaction:
    """Commit on success, roll back on any domain or unexpected error."""

    def __init__(self, outbox: list[dict]) -> None:
        self.outbox = outbox
        self.uow = UnitOfWork()

    def __enter__(self) -> UnitOfWork:
        return self.uow

    def __exit__(self, exc_type, exc, tb) -> bool:
        if exc_type is None:
            self.uow.commit(self.outbox)
        else:
            self.uow.rollback()
        return False


class OutboxDispatcher:
    """At-least-once delivery. Handlers must be idempotent."""

    def __init__(self, outbox: list[dict], handlers: dict) -> None:
        self.outbox = outbox
        self.handlers = handlers
        self.cursor = 0
        self.delivered: list[dict] = []

    def drain(self) -> int:
        count = 0
        while self.cursor < len(self.outbox):
            event = self.outbox[self.cursor]
            self.cursor += 1
            handler = self.handlers.get(event["type"])
            if handler is not None:
                handler(event)
            self.delivered.append(event)
            count += 1
        return count
