"""Publishing.

Connectors are a port. WordPress and export are adapters. The service
never retries a write blindly: a lost response is reconciled by the
stable operation key. Pause is enforced at this write boundary.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Protocol

from release_seo.kernel.errors import Conflict, Forbidden, Invariant
from release_seo.kernel.uow import UnitOfWork


class ResponseLost(Exception):
    """The CMS accepted the write and the response did not return."""


class CmsConnector(Protocol):
    name: str

    def find(self, operation_key: str) -> Optional[dict]:
        ...

    def publish(self, operation_key: str, title: str, body: str) -> dict:
        ...

    def verify(self, remote_id: str) -> dict:
        ...


@dataclass
class WordPressConnector:
    """In-memory stand-in for the posts REST API. One write per key."""

    name: str = "wordpress"
    timeout_after_write: bool = False
    posts: dict[str, dict] = field(default_factory=dict)
    write_count: int = 0

    def find(self, operation_key: str) -> Optional[dict]:
        return self.posts.get(operation_key)

    def publish(self, operation_key: str, title: str, body: str) -> dict:
        existing = self.posts.get(operation_key)
        if existing is not None:
            return existing
        self.write_count += 1
        post = {
            "id": f"wp_{self.write_count}",
            "operation_key": operation_key,
            "title": title,
            "body": body,
            "status": "publish",
        }
        self.posts[operation_key] = post
        if self.timeout_after_write:
            self.timeout_after_write = False
            raise ResponseLost("CMS acknowledged the post but the response was lost")
        return post

    def verify(self, remote_id: str) -> dict:
        for post in self.posts.values():
            if post["id"] == remote_id:
                return {
                    "live": True,
                    "indexed": False,
                    "url": f"https://example.test/{post['operation_key']}",
                    "status": 200,
                }
        raise Invariant("missing_remote", "Remote post disappeared before verify")


@dataclass
class ExportConnector:
    """Sanitised export. Never reported as live."""

    name: str = "export"
    files: dict[str, dict] = field(default_factory=dict)
    write_count: int = 0

    def find(self, operation_key: str) -> Optional[dict]:
        return self.files.get(operation_key)

    def publish(self, operation_key: str, title: str, body: str) -> dict:
        if operation_key in self.files:
            return self.files[operation_key]
        self.write_count += 1
        record = {"id": f"export_{self.write_count}", "title": title, "body": body}
        self.files[operation_key] = record
        return record

    def verify(self, remote_id: str) -> dict:
        return {"live": False, "indexed": False, "url": "", "status": 0}


@dataclass
class PauseSwitch:
    global_pause: bool = False
    paused_sites: set[str] = field(default_factory=set)

    def assert_open(self, site_id: str) -> None:
        if self.global_pause or site_id in self.paused_sites:
            raise Forbidden("paused", "Publishing is paused for this site")


@dataclass
class DeliveryService:
    connector: CmsConnector
    pause: PauseSwitch
    records: dict[tuple[str, str], dict] = field(default_factory=dict)

    def publish_once(
        self,
        tenant_id: str,
        site_id: str,
        operation_key: str,
        body_hash: str,
        title: str,
        body: str,
        uow: UnitOfWork,
    ) -> dict:
        key = (tenant_id, operation_key)
        existing = self.records.get(key)
        if existing is not None:
            if existing["body_hash"] != body_hash:
                raise Conflict(
                    "idempotency_mismatch",
                    "Operation key was already used for a different revision",
                )
            return existing

        remote = self.connector.find(operation_key)
        if remote is None:
            self.pause.assert_open(site_id)
            remote = self.connector.publish(operation_key, title, body)

        record = {
            "tenant_id": tenant_id,
            "site_id": site_id,
            "operation_key": operation_key,
            "body_hash": body_hash,
            "remote_id": remote["id"],
            "connector": self.connector.name,
        }

        def apply() -> None:
            self.records[key] = record

        def revert() -> None:
            self.records.pop(key, None)

        uow.mutate(apply, revert)
        uow.emit({"type": "PublicationRecorded", **record})
        return record

    def verify(self, remote_id: str) -> dict:
        return self.connector.verify(remote_id)
