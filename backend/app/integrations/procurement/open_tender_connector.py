"""
Open Contracting Data Standard (OCDS) Procurement Connector.
Ingests normalized public procurement releases and contract notices from OCDS-compliant APIs.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, Optional
from urllib.parse import urljoin

import httpx

from backend.app.integrations.procurement.base_connector import (
    BaseProcurementConnector,
    ConnectorSyncResult,
    DiscoveredOpportunity,
)


class OpenTenderApiConnector(BaseProcurementConnector):
    """Connector for OCDS (Open Contracting Data Standard) procurement feeds."""

    def validate_configuration(self) -> bool:
        endpoint = self.config.get("endpoint_url")
        if not endpoint:
            raise ValueError("OCDS connector requires 'endpoint_url' in configuration.")
        self.validate_security(endpoint)
        return True

    def _normalize_ocds_release(self, release: Dict[str, Any]) -> Optional[DiscoveredOpportunity]:
        """Maps an OCDS release object into a DiscoveredOpportunity."""
        tender = release.get("tender") or {}
        if not tender:
            return None

        ext_id = str(tender.get("id") or release.get("ocid") or "")
        title = tender.get("title") or release.get("id") or "Untitled Tender"

        # Procuring entity
        procuring_entity = tender.get("procuringEntity") or {}
        buyer_name = procuring_entity.get("name") or release.get("buyer", {}).get("name") or "Public Contracting Authority"

        # Value
        val = tender.get("value") or {}
        budget = None
        if val.get("amount") is not None:
            try:
                budget = float(val["amount"])
            except Exception:
                budget = None
        currency = val.get("currency") or "USD"

        # Dates
        pub_date = None
        date_str = release.get("date")
        if date_str:
            try:
                pub_date = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
            except Exception:
                pass

        tender_period = tender.get("tenderPeriod") or {}
        deadline = None
        end_date_str = tender_period.get("endDate")
        if end_date_str:
            try:
                deadline = datetime.fromisoformat(end_date_str.replace("Z", "+00:00"))
            except Exception:
                pass

        category = tender.get("mainProcurementCategory") or "general"
        status = tender.get("status") or "open"
        summary = tender.get("description")

        # Document links
        documents = tender.get("documents") or []
        doc_url = None
        if documents and isinstance(documents, list) and documents[0].get("url"):
            doc_url = documents[0]["url"]

        return DiscoveredOpportunity(
            external_id=ext_id,
            title=title,
            buyer_name=buyer_name,
            procurement_category=category,
            estimated_budget=budget,
            currency=currency,
            published_date=pub_date,
            submission_deadline=deadline,
            status=status,
            opportunity_url=doc_url or self.config.get("endpoint_url"),
            canonical_summary=summary,
            raw_payload=release,
        )

    async def discover(self, since: Optional[datetime] = None, limit: int = 50) -> ConnectorSyncResult:
        self.validate_configuration()
        endpoint = self.config.get("endpoint_url")
        headers = {"User-Agent": "TenderForge-OCDS-Client/1.0"}

        auth_type = self.config.get("auth_type", "none")
        auth_config = self.config.get("auth_config") or {}
        if auth_type == "api_key" and auth_config.get("api_key"):
            headers["X-API-Key"] = auth_config["api_key"]
        elif auth_type == "bearer" and auth_config.get("token"):
            headers["Authorization"] = f"Bearer {auth_config['token']}"

        result = ConnectorSyncResult(source_id=self.source_id, status="completed")
        params: Dict[str, Any] = {"limit": limit}
        if since:
            params["updated_since"] = since.isoformat()

        max_retries = int(self.config.get("max_retries", 2))
        timeout_seconds = float(self.config.get("timeout_seconds", 15.0))
        max_response_bytes = int(self.security_config.get("max_response_bytes", 10 * 1024 * 1024))

        try:
            data = await self._safe_get_json(
                endpoint=str(endpoint),
                headers=headers,
                params=params,
                timeout_seconds=timeout_seconds,
                max_retries=max_retries,
                max_response_bytes=max_response_bytes,
            )

            releases = data.get("releases", [])
            for rel in releases[:limit]:
                opp = self._normalize_ocds_release(rel)
                if opp:
                    result.opportunities.append(opp)

            result.items_discovered = len(result.opportunities)
            result.items_ingested = len(result.opportunities)
            result.completed_at = datetime.now(timezone.utc)
        except Exception as exc:
            result.status = "failed"
            result.errors.append(f"HTTP fetch failed for {endpoint}: {str(exc)}")
            result.completed_at = datetime.now(timezone.utc)

        return result

    async def _safe_get_json(
        self,
        endpoint: str,
        headers: Dict[str, str],
        params: Optional[Dict[str, Any]],
        timeout_seconds: float,
        max_retries: int,
        max_response_bytes: int,
        max_redirects: int = 3,
    ) -> Dict[str, Any]:
        """Execute an HTTP GET with SSRF redirect validation, bounded retries, 429 handling, and size limit."""
        current_url = endpoint
        for attempt in range(max_retries + 1):
            async with httpx.AsyncClient(timeout=timeout_seconds, follow_redirects=False) as client:
                redirects = 0
                url = current_url
                req_params = params
                while True:
                    self.validate_security(url)
                    resp = await client.get(url, headers=headers, params=req_params)
                    req_params = None  # Query params only on initial request
                    if resp.status_code in (301, 302, 303, 307, 308):
                        redirects += 1
                        if redirects > max_redirects:
                            raise ValueError(f"Exceeded max redirects ({max_redirects}).")
                        location = resp.headers.get("location")
                        if not location:
                            raise ValueError("Redirect response missing Location header.")
                        url = urljoin(url, location)
                        self.validate_security(url)
                        continue
                    break

                if resp.status_code == 429 or resp.status_code >= 500:
                    if attempt < max_retries:
                        retry_after = resp.headers.get("retry-after")
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else (0.5 * (2**attempt))
                        await asyncio.sleep(min(delay, 5.0))
                        continue

                resp.raise_for_status()
                if len(resp.content) > max_response_bytes:
                    raise ValueError(
                        f"Response size ({len(resp.content)} bytes) exceeds max limit ({max_response_bytes} bytes)."
                    )
                return resp.json()

        raise ValueError("Exhausted retries fetching OCDS endpoint.")

    async def fetch_details(self, external_id: str) -> Optional[DiscoveredOpportunity]:
        self.validate_configuration()
        endpoint = f"{self.config.get('endpoint_url')}/{external_id}"
        self.validate_security(endpoint)
        try:
            data = await self._safe_get_json(
                endpoint=endpoint,
                headers={"User-Agent": "TenderForge-OCDS-Client/1.0"},
                params=None,
                timeout_seconds=float(self.config.get("timeout_seconds", 15.0)),
                max_retries=int(self.config.get("max_retries", 1)),
                max_response_bytes=int(self.security_config.get("max_response_bytes", 10 * 1024 * 1024)),
            )
            return self._normalize_ocds_release(data)
        except Exception:
            return None

