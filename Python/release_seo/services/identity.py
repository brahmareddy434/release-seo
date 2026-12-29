"""Identity and tenancy.

A tenant is the paying organisation. Membership is the only way a caller
acts. Browser-supplied tenant ids are never trusted by themselves: every
method takes the tenant resolved from the membership.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.errors import Forbidden, NotFound
from release_seo.kernel.ids import new_id

ROLES = frozenset({"owner", "editor", "reviewer", "viewer"})


@dataclass
class Tenant:
    id: str
    name: str
    plan: str
    state: str = "active"


@dataclass
class Membership:
    tenant_id: str
    user_id: str
    role: str


@dataclass
class IdentityService:
    tenants: dict[str, Tenant] = field(default_factory=dict)
    memberships: list[Membership] = field(default_factory=list)

    def create_tenant(self, name: str, owner_id: str, plan: str = "growth") -> Tenant:
        tenant = Tenant(id=new_id("ten"), name=name, plan=plan)
        self.tenants[tenant.id] = tenant
        self.memberships.append(Membership(tenant.id, owner_id, "owner"))
        return tenant

    def add_member(self, tenant_id: str, actor_id: str, user_id: str, role: str) -> Membership:
        self.require(tenant_id, actor_id, {"owner"})
        if role not in ROLES:
            raise Forbidden("unknown_role", f"Unknown role {role}")
        membership = Membership(tenant_id, user_id, role)
        self.memberships.append(membership)
        return membership

    def role_of(self, tenant_id: str, user_id: str) -> str:
        for membership in self.memberships:
            if membership.tenant_id == tenant_id and membership.user_id == user_id:
                return membership.role
        raise NotFound("No membership for this tenant")

    def require(self, tenant_id: str, user_id: str, allowed: set[str]) -> str:
        if tenant_id not in self.tenants:
            raise NotFound("Unknown tenant")
        role = self.role_of(tenant_id, user_id)
        if role not in allowed:
            raise Forbidden("role_denied", f"{role} cannot perform this action")
        return role
