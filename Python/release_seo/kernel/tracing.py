"""W3C trace context propagated across service boundaries.

Spans live on a tracer the composition root owns. Services receive the
tracer; they do not construct a global one. ContextVar keeps the parent
span so a gateway call and a worker share one trace without a framework.
"""

from __future__ import annotations

import contextvars
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Iterator, Optional


def _hex(n: int) -> str:
    return uuid.uuid4().hex[:n]


@dataclass
class Span:
    trace_id: str
    span_id: str
    parent_span_id: Optional[str]
    name: str
    service: str
    started_at: datetime
    ended_at: Optional[datetime] = None
    status: str = "ok"
    attributes: dict = field(default_factory=dict)

    def finish(self, status: str = "ok") -> None:
        self.ended_at = datetime.now(timezone.utc)
        self.status = status

    @property
    def duration_ms(self) -> int:
        if self.ended_at is None:
            return 0
        delta = self.ended_at - self.started_at
        return int(delta.total_seconds() * 1000)


_current: contextvars.ContextVar[Optional[Span]] = contextvars.ContextVar(
    "release_seo_span", default=None
)


class Tracer:
    def __init__(self) -> None:
        self.spans: list[Span] = []

    def start(
        self,
        name: str,
        service: str,
        attributes: Optional[dict] = None,
        parent: Optional[Span] = None,
    ) -> Span:
        parent = parent if parent is not None else _current.get()
        span = Span(
            trace_id=parent.trace_id if parent else _hex(32),
            span_id=_hex(16),
            parent_span_id=parent.span_id if parent else None,
            name=name,
            service=service,
            started_at=datetime.now(timezone.utc),
            attributes=dict(attributes or {}),
        )
        self.spans.append(span)
        return span

    def scope(
        self, name: str, service: str, attributes: Optional[dict] = None
    ) -> "_Scope":
        return _Scope(self, name, service, attributes)

    def traceparent(self, span: Optional[Span] = None) -> Optional[str]:
        span = span or _current.get()
        if span is None:
            return None
        return f"00-{span.trace_id}-{span.span_id}-01"

    def continue_from(self, traceparent: str) -> Span:
        """Open a child of a remote parent. Used at each service edge."""
        parts = (traceparent or "").split("-")
        if len(parts) != 4 or len(parts[1]) != 32 or len(parts[2]) != 16:
            raise ValueError("malformed traceparent")
        remote = Span(
            trace_id=parts[1],
            span_id=parts[2],
            parent_span_id=None,
            name="remote",
            service="edge",
            started_at=datetime.now(timezone.utc),
        )
        return self.start("inbound", "edge", parent=remote)


class _Scope:
    def __init__(
        self, tracer: Tracer, name: str, service: str, attributes: Optional[dict]
    ) -> None:
        self._tracer = tracer
        self._name = name
        self._service = service
        self._attributes = attributes
        self.span: Optional[Span] = None
        self._token: Optional[contextvars.Token] = None

    def __enter__(self) -> Span:
        self.span = self._tracer.start(self._name, self._service, self._attributes)
        self._token = _current.set(self.span)
        return self.span

    def __exit__(self, exc_type, exc, tb) -> bool:
        assert self.span is not None and self._token is not None
        if exc is not None:
            self.span.attributes["error"] = str(exc)
        self.span.finish("error" if exc else "ok")
        _current.reset(self._token)
        return False


def iter_tree(spans: list[Span]) -> Iterator[tuple[int, Span]]:
    by_parent: dict[Optional[str], list[Span]] = {}
    for span in spans:
        by_parent.setdefault(span.parent_span_id, []).append(span)

    def walk(parent: Optional[str], depth: int) -> Iterator[tuple[int, Span]]:
        for span in by_parent.get(parent, []):
            yield depth, span
            yield from walk(span.span_id, depth + 1)

    yield from walk(None, 0)
