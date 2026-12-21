"""Opt-in history of aggregate facts. Trusted host binds an authenticated tenant."""

import json
import sqlite3
from datetime import date, timedelta

from .governance import identity, now
from .utils import encode

KINDS = {
    "snapshot",
    "metric",
    "benchmark",
    "analysis",
    "decision",
    "recommendation",
    "approval",
    "experiment",
    "forecast_error",
}


def check_payload(x, tenant):
    if isinstance(x, dict):
        for k, v in x.items():
            if k == "tenant_id" and v != tenant:
                raise PermissionError("Foreign tenant")
            if k.lower() in (
                "name",
                "email",
                "e_mail",
                "full_name",
                "phone",
                "token",
                "key",
                "password",
                "access_token",
                "authorization",
                "api_key",
                "customer_id",
                "user_id",
                "cookie",
                "address",
                "raw",
                "secret",
                "ip",
            ):
                raise ValueError("Store pseudonymous aggregates only")
            check_payload(v, tenant)
    elif isinstance(x, (tuple, list)):
        for v in x:
            check_payload(v, tenant)
    elif isinstance(x, str) and ("@" in x or x.lower().startswith(("bearer ", "sk-"))):
        raise ValueError("Potential personal data or credential")


class History:
    def __init__(self, ctx, connection, retention_days=90, backend="sqlite"):
        if type(retention_days) is not int or not 1 <= retention_days <= 3650:
            raise ValueError("Invalid retention")
        if backend not in ("sqlite", "postgres"):
            raise ValueError("Unknown backend")
        self.ctx = ctx
        self.db = connection
        self.retention = retention_days
        self.postgres = backend == "postgres"
        if not self.postgres:
            self.db.execute("PRAGMA secure_delete=ON")
            self.db.execute(
                "CREATE TABLE IF NOT EXISTS ads_memory(tenant TEXT NOT NULL,kind TEXT NOT NULL,ref TEXT NOT NULL,created TEXT NOT NULL,expires TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(tenant,kind,ref))"
            )

    @classmethod
    def local(cls, ctx, path, retention_days=90):
        from pathlib import Path

        if str(path) != ":memory:" and Path(path).is_symlink():
            raise ValueError("Invalid local store")
        return cls(ctx, sqlite3.connect(path), retention_days)

    def _run(self, query, *params):
        if self.postgres:
            query = query.replace("?", "%s")
        try:
            cursor = self.db.execute(query, (self.ctx.tenant, *params))
            vals = cursor.fetchall() if cursor.description else cursor.rowcount
            self.db.commit()
            return vals
        except Exception:
            self.db.rollback()
            raise

    def put(self, kind, ref, payload):
        if kind not in KINDS or not isinstance(payload, dict):
            raise ValueError("Unsupported record")
        check_payload(payload, self.ctx.tenant)
        stamp = now()
        expiry = str(date.fromisoformat(stamp[:10]) + timedelta(days=self.retention))
        encoded = encode(payload)
        if len(encoded) > 2000000:
            raise ValueError("Record too large")
        self._run(
            "INSERT INTO ads_memory(tenant,kind,ref,created,expires,payload) VALUES(?,?,?,?,?,?)",
            kind,
            identity(ref),
            stamp,
            expiry,
            encoded,
        )

    def list(self, kind):
        if kind not in KINDS:
            raise ValueError("Unknown record type")
        rows = self._run(
            "SELECT ref,created,payload FROM ads_memory WHERE tenant=? AND kind=? AND expires>? ORDER BY created,ref",
            kind,
            now()[:10],
        )
        return [dict(ref=r, created=s, payload=json.loads(data)) for r, s, data in rows]

    def delete(self, kind, ref):
        return self._run(
            "DELETE FROM ads_memory WHERE tenant=? AND kind=? AND ref=?",
            kind,
            identity(ref),
        )

    def purge_expired(self):
        return self._run("DELETE FROM ads_memory WHERE tenant=? AND expires<=?", now()[:10])

    def close(self):
        self.db.close()
