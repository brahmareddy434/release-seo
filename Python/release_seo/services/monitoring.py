"""Findings. Observations collapse to a stable page + rule fingerprint."""

from __future__ import annotations

from dataclasses import dataclass, field

from release_seo.kernel.ids import new_id


@dataclass
class Finding:
    id: str
    tenant_id: str
    site_id: str
    fingerprint: str
    rule: str
    severity: str
    summary: str
    status: str = "open"


@dataclass
class MonitoringService:
    findings: dict[str, Finding] = field(default_factory=dict)

    def observe(
        self,
        tenant_id: str,
        site_id: str,
        url: str,
        rule: str,
        severity: str,
        summary: str,
    ) -> Finding:
        fingerprint = f"{site_id}|{url}|{rule}"
        for finding in self.findings.values():
            if finding.tenant_id == tenant_id and finding.fingerprint == fingerprint:
                finding.summary = summary
                finding.severity = severity
                if finding.status == "resolved":
                    finding.status = "open"
                return finding
        finding = Finding(
            id=new_id("find"),
            tenant_id=tenant_id,
            site_id=site_id,
            fingerprint=fingerprint,
            rule=rule,
            severity=severity,
            summary=summary,
        )
        self.findings[finding.id] = finding
        return finding

    def for_tenant(self, tenant_id: str) -> list[Finding]:
        return [item for item in self.findings.values() if item.tenant_id == tenant_id]
