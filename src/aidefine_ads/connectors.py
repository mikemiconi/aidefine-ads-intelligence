"""Documented reporting requests. Authentication, egress and account grants belong to the host."""

import json
import re
import time
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from urllib.parse import quote

from .governance import Context, identity, now
from .ingestion import objects, unpack
from .normalization import normalize
from .schemas import field

CORE = ("spend", "impressions", "clicks")
REPORTS = {
    "chatgpt": CORE + ("conversions",),
    "google_ads": CORE + ("conversions", "conversion_value"),
    "ga4": ("sessions", "engaged_sessions", "conversions"),
    "meta": CORE,
    "tiktok": CORE,
    "sheets": ("mapped_columns",),
    "drive": ("mapped_columns",),
}
HOSTS = {
    "chatgpt": "api.ads.openai.com",
    "google_ads": "googleads.googleapis.com",
    "ga4": "analyticsdata.googleapis.com",
    "meta": "graph.facebook.com",
    "tiktok": "business-api.tiktok.com",
    "sheets": "sheets.googleapis.com",
    "drive": "www.googleapis.com",
}


class ConnectorError(Exception):
    pass


@dataclass(frozen=True)
class Request:
    method: str
    url: str
    params: dict
    body: dict | None = None


@dataclass(frozen=True)
class Grant:
    tenant: str
    provider: str
    accounts: tuple[str, ...]
    authorized: bool = False


class Connector:
    """Transport callback receives (grant, account, request), returns status, headers, decoded body."""

    def __init__(self, ctx: Context, grant: Grant, transport=None, sleep=time.sleep):
        ctx.check(grant.tenant)
        if grant.provider not in REPORTS:
            raise ValueError("Use export adapter")
        self.ctx = ctx
        self.grant = grant
        self.provider = grant.provider
        self.transport = transport
        self.sleep = sleep

    def capabilities(self):
        return {
            "metrics": REPORTS[self.provider],
            "read_only": True,
            "creative": self.provider in ("meta", "tiktok"),
            "discovery": "host grant and observed report only",
            "verification": "mock",
            "write": False,
        }

    def status(self):
        return (
            "HOST_GRANT_ONLY"
            if self.transport and self.grant.authorized is True
            else "REQUIRES AUTHENTICATION"
        )

    def accounts(self):
        return list(self.grant.accounts) if self.status() == "HOST_GRANT_ONLY" else []

    def validate(self, account, start, end):
        if identity(account) not in self.accounts():
            raise PermissionError("Missing scoped grant")
        if date.fromisoformat(start) > date.fromisoformat(end) or any(
            str(date.fromisoformat(x)) != x for x in [start, end]
        ):
            raise ValueError("Invalid range")
        if self.provider in (
            "google_ads",
            "ga4",
            "meta",
            "tiktok",
        ) and not re.fullmatch("[0-9]+", account):
            raise ValueError("Expected numeric ID")

    def _plan(self, acct, start, end, zone, page, creative, cell_range):
        provider = self.provider
        base = "https://" + HOSTS[provider]
        if provider == "chatgpt":
            span = json.dumps(dict(type="date_range", since=start, until=end, timezone=zone))
            q = {
                "aggregation_level": "campaign",
                "time_granularity": "daily",
                "time_ranges[]": span,
                "fields[]": [
                    "campaign_id",
                    "campaign_name",
                    "readable_time",
                    "conversions",
                    "impressions",
                    "clicks",
                    "spend",
                ],
            }
            if page:
                q["after"] = page
            return Request("GET", base + "/v1/ad_account/insights", q)
        if provider == "google_ads":
            query = (
                "SELECT campaign.id, campaign.name, segments.date, metrics.impressions, metrics.clicks, metrics.cost_micros, metrics.conversions, metrics.conversions_value FROM campaign WHERE segments.date BETWEEN '"
                + start
                + "' AND '"
                + end
                + "'"
            )
            return Request(
                "POST",
                base + f"/v26/customers/{acct}/googleAds:search",
                {},
                dict(query=query, **({"pageToken": page} if page else {})),
            )
        if provider == "ga4":
            return Request(
                "POST",
                base + f"/v1beta/properties/{acct}:runReport",
                {},
                {
                    "dateRanges": [{"startDate": start, "endDate": end}],
                    "dimensions": [
                        {"name": n}
                        for n in ("date", "sessionCampaignId", "sessionCampaignName")
                    ],
                    "metrics": [
                        {"name": n} for n in ("sessions", "engagedSessions", "keyEvents")
                    ],
                    "limit": "10000",
                    "offset": str(page or 0),
                },
            )
        if provider == "meta":
            q = {
                "level": "ad" if creative else "campaign",
                "fields": "campaign_id,campaign_name,date_start,spend,impressions,clicks"
                + (",ad_id" if creative else ""),
                "time_range": json.dumps({"since": start, "until": end}),
                "time_increment": "1",
            }
            if page:
                q["after"] = page
            return Request("GET", base + f"/v27.0/act_{acct}/insights", q)
        if provider == "tiktok":
            return Request(
                "GET",
                base + "/open_api/v1.3/report/integrated/get/",
                {
                    "advertiser_id": acct,
                    "report_type": "BASIC",
                    "data_level": "AUCTION_AD" if creative else "AUCTION_CAMPAIGN",
                    "dimensions": json.dumps(
                        ["ad_id" if creative else "campaign_id", "stat_time_day"]
                    ),
                    "metrics": json.dumps(
                        ["spend", "impressions", "clicks", "campaign_id"]
                        if creative
                        else list(CORE)
                    ),
                    "start_date": start,
                    "end_date": end,
                    "page": page or 1,
                    "page_size": 100,
                },
            )
        if provider == "sheets":
            if not cell_range or len(cell_range) > 160:
                raise ValueError("Authorized A1 range required")
            return Request(
                "GET",
                base + f"/v4/spreadsheets/{acct}/values/" + quote(cell_range, safe=""),
                {"majorDimension": "ROWS", "valueRenderOption": "FORMATTED_VALUE"},
            )
        return Request("GET", base + f"/drive/v3/files/{acct}/export", {"mimeType": "text/csv"})

    def _call(self, acct, req):
        for retry in range(3):
            try:
                status, headers, data = self.transport(self.grant, acct, req)
            except Exception:
                raise ConnectorError("Transport failed") from None
            if status == 200:
                return data
            if status in (401, 403):
                raise PermissionError("Account authorization required")
            if status not in (429, 500, 502, 503, 504) or retry == 2:
                raise ConnectorError("Report not retrieved")
            delay = str(headers.get("Retry-After", 2**retry))
            if not delay.isdigit() or len(delay) > 2 or int(delay) > 30:
                raise ConnectorError("Retry later")
            self.sleep(max(1, int(delay)))
        raise ConnectorError("Retry limit")

    def _decode(self, data, page):
        p = self.provider
        next_page = None
        if p == "drive":
            return unpack(data, ".csv"), None
        if p == "sheets":
            table = data["values"]
            width = len(table[0])
            return objects([r + [None] * (width - len(r)) for r in table]), None
        if "error" in data:
            raise ConnectorError("Provider returned an error")
        batch = []
        if p == "google_ads":
            for r in data["results"]:
                metrics = r["metrics"]
                cost = metrics.get("costMicros")
                batch.append(
                    dict(
                        campaign_id=r["campaign"]["id"],
                        campaign_name=r["campaign"].get("name"),
                        date=r["segments"]["date"],
                        spend=Decimal(str(cost)) / 1000000 if cost is not None else None,
                        impressions=metrics.get("impressions"),
                        clicks=metrics.get("clicks"),
                        conversions=metrics.get("conversions"),
                        conversion_value=metrics.get("conversionsValue"),
                        conversion_origin="platform",
                    )
                )
            next_page = data.get("nextPageToken")
        elif p == "ga4":
            if data.get("metadata", {}).get("subjectToThresholding") or data.get(
                "metadata", {}
            ).get("dataLossFromOtherRow"):
                raise ConnectorError("Incomplete analytics report")
            dh = [h["name"] for h in data["dimensionHeaders"]]
            mh = [h["name"] for h in data["metricHeaders"]]
            for r in data["rows"]:
                dim = dict(zip(dh, [x.get("value") for x in r["dimensionValues"]], strict=True))
                val = dict(zip(mh, [x.get("value") for x in r["metricValues"]], strict=True))
                batch.append(
                    dict(
                        date=dim["date"],
                        campaign_id=dim["sessionCampaignId"],
                        campaign_name=dim["sessionCampaignName"],
                        sessions=val["sessions"],
                        engaged_sessions=val["engagedSessions"],
                        conversions=val["keyEvents"],
                        conversion_origin="analytics",
                    )
                )
            offset = (page or 0) + len(batch)
            if offset < int(data["rowCount"]):
                next_page = offset
        elif p == "tiktok":
            if data["code"] != 0:
                raise ConnectorError("Provider reporting error")
            for r in data["data"]["list"]:
                m = r["metrics"]
                dims = r["dimensions"]
                batch.append(
                    {
                        "campaign_id": dims.get("campaign_id") or m.get("campaign_id"),
                        "ad_id": dims.get("ad_id"),
                        "date": dims["stat_time_day"].removesuffix(" 00:00:00"),
                        **{k: m.get(k) for k in CORE},
                    }
                )
            pi = data["data"]["page_info"]
            if int(pi["page"]) != (page or 1):
                raise ConnectorError("Page out of order")
            if int(pi["total_page"]) > int(pi["page"]):
                next_page = int(pi["page"]) + 1
        else:
            for r in data["data"]:
                stamp = r["readable_time" if p == "chatgpt" else "date_start"]
                if p == "meta" and r.get("date_stop", stamp) != stamp:
                    raise ConnectorError("Daily breakdown required")
                batch.append(
                    {
                        **{
                            k: r.get(k)
                            for k in ("campaign_id", "campaign_name", "ad_id", *CORE)
                        },
                        "date": stamp,
                        **(
                            {
                                "conversions": r.get("conversions"),
                                "conversion_origin": "platform",
                            }
                            if p == "chatgpt"
                            else {}
                        ),
                    }
                )
            if p == "chatgpt":
                if type(data["has_more"]) is not bool:
                    raise ConnectorError("Invalid pagination")
                if data["has_more"]:
                    next_page = data["last_id"]
                    if not next_page:
                        raise ConnectorError("Missing cursor")
            elif data.get("paging", {}).get("next"):
                # Never follow third party URLs, even from a provider response.
                next_page = data["paging"]["cursors"]["after"]
                if not next_page:
                    raise ConnectorError("Missing cursor")
        return batch, next_page

    def performance(
        self,
        account,
        start,
        end,
        zone,
        *,
        currency=None,
        creative=False,
        cell_range=None,
        locale="en",
        origin=None,
    ):
        self.validate(account, start, end)
        if not field("timezone", zone):
            raise ValueError("Timezone required")
        if creative and not self.capabilities()["creative"]:
            raise ValueError("Ad breakdown unsupported")
        page = None
        seen = set()
        rows = []
        stamp = now()
        for _ in range(100):
            request = self._plan(account, start, end, zone, page, creative, cell_range)
            data = self._call(account, request)
            try:
                batch, cursor = self._decode(data, page)
            except Exception:
                raise ConnectorError(
                    "Invalid response, check version, scope and completeness"
                ) from None
            if cursor is not None and (
                not batch
                or not isinstance(cursor, (str, int))
                or cursor in seen
                or len(str(cursor)) > 1024
            ):
                raise ConnectorError("Pagination stalled")
            for r in batch:
                if self.provider not in ("drive", "sheets"):
                    r.update(account_id=account, source_platform=self.provider)
                    if creative and not r.get("ad_id"):
                        raise ConnectorError("Missing ad breakdown")
                rows.append(r)
            if len(rows) > 50000:
                raise ConnectorError("Narrow the range")
            if cursor is None:
                break
            seen.add(cursor)
            page = cursor
        else:
            raise ConnectorError("Page limit")
        if not rows:
            raise ConnectorError("No observations, do not impute zeros")
        defaults = {
            "data_source": self.provider + "_report",
            "timezone": zone,
            "collection_timestamp": stamp,
        }
        if origin:
            defaults["provenance"] = origin
        if currency:
            defaults["currency"] = currency
        v, clean = normalize(rows, self.ctx, defaults, locale=locale)
        if not v["valid"] or v["duplicate_rows_removed"]:
            raise ConnectorError("Report failed validation or overlapped")
        if any(
            not r.get("date")
            or not start <= r["date"] <= end
            or r.get("timezone") != zone
            or (currency and r.get("currency") != currency)
            for r in clean
        ):
            raise ConnectorError("Out-of-scope response")
        return v, clean

    def campaigns(self, *args, **kwargs):
        _, data = self.performance(*args, **kwargs)
        return sorted({r["campaign_id"] for r in data if r.get("campaign_id")})

    def creative_performance(self, *args, **kwargs):
        return self.performance(*args, creative=True, **kwargs)


def aggregate_export(provider, rows, ctx, **kwargs):
    """Additional providers use authorized, pre-aggregated exports. No order or user records."""
    origins = {
        "spotify": "platform",
        "linkedin": "platform",
        "hubspot": "crm",
        "shopify": "backend",
        "supabase": None,
        "native": None,
    }
    if provider not in origins:
        raise ValueError("Unsupported export origin")
    defaults = {"data_source": provider + "_export"}
    if provider not in ("supabase", "native"):
        defaults["source_platform"] = provider
    if origins[provider]:
        defaults["conversion_origin"] = origins[provider]
    v, clean = normalize(rows, ctx, defaults, **kwargs)
    if any(
        any(r.get(k) != val for k, val in defaults.items() if k != "data_source") for r in clean
    ):
        raise ValueError("Conflicting export origin")
    return v, clean
