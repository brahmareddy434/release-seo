"""Sites and the policy that decides what may be scanned or written.

SitePolicy is a pure rule. It does not fetch the network. Callers pass
the already-resolved host so redirects are re-checked by the edge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlparse

from release_seo.kernel.errors import Forbidden, Invariant, NotFound
from release_seo.kernel.ids import new_id

_BLOCKED_HOSTS = frozenset({"localhost", "metadata.google.internal"})
_BLOCKED_PREFIXES = ("127.", "10.", "192.168.", "169.254.", "0.")


@dataclass
class Site:
    id: str
    tenant_id: str
    host: str
    locale: str
    goal: str
    verified: bool = False
    paused: bool = False


@dataclass(frozen=True)
class SitePolicy:
    allowed_hosts: frozenset[str]
    allowed_path_prefix: str = "/"

    def assert_public(self, url: str) -> str:
        parsed = urlparse(url)
        if parsed.scheme not in {"https", "http"}:
            raise Invariant("scheme", "Only http(s) URLs are accepted")
        host = (parsed.hostname or "").lower().rstrip(".")
        if not host or host in _BLOCKED_HOSTS or host.endswith(".local"):
            raise Forbidden("blocked_host", "Private or local hosts are denied")
        if any(host.startswith(prefix) for prefix in _BLOCKED_PREFIXES):
            raise Forbidden("blocked_host", "Private network addresses are denied")
        if host not in self.allowed_hosts:
            raise Forbidden("host_not_allowed", "Host is outside the verified site")
        path = parsed.path or "/"
        if not path.startswith(self.allowed_path_prefix):
            raise Forbidden("path_not_allowed", "Path is outside the approved scope")
        return host


@dataclass
class SiteService:
    sites: dict[str, Site] = field(default_factory=dict)

    def register(self, tenant_id: str, host: str, locale: str, goal: str) -> Site:
        policy = SitePolicy(allowed_hosts=frozenset({host.lower()}))
        policy.assert_public(f"https://{host}/")
        site = Site(
            id=new_id("site"),
            tenant_id=tenant_id,
            host=host.lower(),
            locale=locale,
            goal=goal,
        )
        self.sites[site.id] = site
        return site

    def verify(self, tenant_id: str, site_id: str) -> Site:
        site = self.get(tenant_id, site_id)
        site.verified = True
        return site

    def get(self, tenant_id: str, site_id: str) -> Site:
        site = self.sites.get(site_id)
        if site is None or site.tenant_id != tenant_id:
            raise NotFound("Site not found")
        return site

    def policy_for(self, tenant_id: str, site_id: str) -> SitePolicy:
        site = self.get(tenant_id, site_id)
        return SitePolicy(allowed_hosts=frozenset({site.host}))
