"""The local boundary cannot be relaxed by imported fields or a provider."""

import re
from dataclasses import dataclass
from datetime import UTC, datetime


def identity(s):
    if not isinstance(s, str) or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,79}", s):
        raise ValueError("Invalid tenant or scoped identifier")
    return s


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Context:
    tenant: str
    mode: str = "READ"

    def __post_init__(self):
        identity(self.tenant)
        if self.mode not in ("READ", "PREPARE"):
            raise PermissionError("WRITE disabled")

    def check(self, tenant):
        if self.tenant != tenant:
            raise PermissionError("Tenant mismatch")

    def prepare(self, decision):
        if self.mode != "PREPARE":
            raise PermissionError("PREPARE required")
        return {
            "tenant_id": self.tenant,
            "mode": "PREPARE",
            "requires_approval": True,
            "dispatchable": False,
            "proposal": decision,
            "action": "review_only",
        }

    def execute(self, *args, **kwargs):
        raise PermissionError("Campaign changes disabled")


def manifest():
    return {
        "tool": "aidefine.ads.analyze",
        "modes": ["READ", "PREPARE"],
        "default": "READ",
        "permissions": ["aggregate_data:read"],
        "mutations": False,
        "model_role": "explanation",
        "scheduler": {
            "enabled": False,
            "required_inputs": [
                "tenant",
                "source_grant",
                "period",
                "policy",
                "idempotency_key",
            ],
        },
        "authority": "Hermes when provided by host",
        "approval_callback": None,
    }
