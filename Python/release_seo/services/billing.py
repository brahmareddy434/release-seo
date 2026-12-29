"""Usage ledger.

Reserve before paid work, settle once, release what was not used.
Replaying the same reservation id does not charge twice.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.errors import Conflict, Invariant


@dataclass
class BillingService:
    reservations: dict[tuple[str, str], dict] = field(default_factory=dict)
    settled_total: dict[str, int] = field(default_factory=dict)

    def reserve(self, tenant_id: str, reservation_id: str, units: int) -> dict:
        if units < 1:
            raise Invariant("budget", "Reservation must be at least one unit")
        key = (tenant_id, reservation_id)
        existing = self.reservations.get(key)
        if existing is not None:
            if existing["units"] != units:
                raise Conflict(
                    "reservation_mismatch",
                    "Reservation id was reused with a different size",
                )
            return existing
        record = {
            "tenant_id": tenant_id,
            "reservation_id": reservation_id,
            "units": units,
            "settled": 0,
            "released": False,
        }
        self.reservations[key] = record
        return record

    def settle(self, tenant_id: str, reservation_id: str, used: int) -> dict:
        record = self._get(tenant_id, reservation_id)
        if used > record["units"]:
            raise Invariant("budget", "Usage exceeds the reservation")
        if record["settled"]:
            if record["settled"] != used:
                raise Conflict("settle_mismatch", "Reservation was already settled")
            return record
        record["settled"] = used
        record["released"] = used < record["units"]
        self.settled_total[tenant_id] = self.settled_total.get(tenant_id, 0) + used
        return record

    def _get(self, tenant_id: str, reservation_id: str) -> dict:
        record = self.reservations.get((tenant_id, reservation_id))
        if record is None:
            raise Invariant("no_reservation", "Paid work requires a reservation")
        return record
