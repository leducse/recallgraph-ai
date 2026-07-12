from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urlencode

from recallgraph_ai.models import RecallRecord


@dataclass(frozen=True)
class SourceSpec:
    name: str
    base_url: str
    data_kind: str
    auth_required: bool
    limitations: list[str]


class CPSCRecallSource:
    spec = SourceSpec(
        name="cpsc",
        base_url="https://www.saferproducts.gov/RestWebServices/Recall",
        data_kind="consumer_product_recalls",
        auth_required=False,
        limitations=[
            "REST API coverage and fields should be validated against CPSC docs before production use.",
            "Tests should use cached fixtures rather than live calls.",
        ],
    )

    def build_url(self, product_name: str | None = None, recall_id: str | None = None) -> str:
        params = {"format": "json"}
        if product_name:
            params["ProductName"] = product_name
        if recall_id:
            params["RecallID"] = recall_id
        return f"{self.spec.base_url}?{urlencode(params)}"

    def normalize_item(self, item: dict) -> RecallRecord:
        products = item.get("Products") or []
        product_names = [
            product.get("Name", "").strip()
            for product in products
            if isinstance(product, dict) and product.get("Name")
        ]
        hazards = [
            hazard.get("Name", "").strip()
            for hazard in item.get("Hazards", []) or []
            if isinstance(hazard, dict) and hazard.get("Name")
        ]
        return RecallRecord(
            source="cpsc",
            source_id=str(item.get("RecallID", "")),
            title=item.get("Title", ""),
            organization=item.get("Manufacturer", "") or item.get("Importer", ""),
            product_names=product_names,
            categories=[product.get("Category", "") for product in products if isinstance(product, dict)],
            hazards=hazards,
            recall_class=item.get("RecallType", ""),
            event_date=item.get("RecallDate", ""),
            url=item.get("URL", ""),
            description=item.get("Description", ""),
            remedy=item.get("Remedy", ""),
            metadata={"raw_source": "cpsc"},
        )


class OpenFDAEnforcementSource:
    def __init__(self, endpoint: str = "food") -> None:
        if endpoint not in {"food", "device", "drug"}:
            raise ValueError("endpoint must be one of: food, device, drug")
        self.endpoint = endpoint
        self.spec = SourceSpec(
            name=f"openfda_{endpoint}",
            base_url=f"https://api.fda.gov/{endpoint}/enforcement.json",
            data_kind=f"{endpoint}_enforcement_reports",
            auth_required=False,
            limitations=[
                "openFDA enforcement reports are not a complete alerting product.",
                "FDA notes that updates and record interpretations need source-specific care.",
                "Tests should use cached fixtures rather than live calls.",
            ],
        )

    def build_url(self, search: str | None = None, limit: int = 100) -> str:
        params: dict[str, str | int] = {"limit": limit}
        if search:
            params["search"] = search
        return f"{self.spec.base_url}?{urlencode(params)}"

    def normalize_item(self, item: dict) -> RecallRecord:
        source = f"openfda_{self.endpoint}"
        return RecallRecord(
            source=source,
            source_id=item.get("recall_number", "") or item.get("event_id", ""),
            title=item.get("reason_for_recall", "")[:120],
            organization=item.get("recalling_firm", ""),
            product_names=[item.get("product_description", "")],
            categories=[self.endpoint],
            hazards=[item.get("classification", ""), item.get("reason_for_recall", "")],
            recall_class=item.get("classification", ""),
            event_date=item.get("report_date", "") or item.get("recall_initiation_date", ""),
            url="https://open.fda.gov/apis/",
            description=item.get("product_description", ""),
            remedy=item.get("voluntary_mandated", "") or item.get("status", ""),
            distribution=item.get("distribution_pattern", ""),
            metadata={"raw_source": source, "status": item.get("status", "")},
        )


class NHTSARecallSource:
    spec = SourceSpec(
        name="nhtsa",
        base_url="https://api.nhtsa.gov/recalls/recallsByVehicle",
        data_kind="vehicle_recalls",
        auth_required=False,
        limitations=[
            "Vehicle APIs have specific query shapes and rate limits.",
            "Use cached fixtures for CI and live calls only for bounded backfills.",
        ],
    )

    def build_url(self, make: str, model: str, model_year: int) -> str:
        params = {"make": make, "model": model, "modelYear": model_year}
        return f"{self.spec.base_url}?{urlencode(params)}"

    def normalize_item(self, item: dict) -> RecallRecord:
        make = item.get("Make", "")
        model = item.get("Model", "")
        model_year = str(item.get("ModelYear", "")).strip()
        product_name = " ".join(part for part in [model_year, make, model] if part).strip()
        consequence = item.get("Consequence", "")
        component = item.get("Component", "")
        return RecallRecord(
            source="nhtsa",
            source_id=item.get("NHTSACampaignNumber", "") or item.get("ReportReceivedDate", ""),
            title=item.get("Summary", "")[:120] or f"{product_name} vehicle recall",
            organization=item.get("Manufacturer", ""),
            product_names=[product_name or item.get("Model", "")],
            categories=["vehicle", component.lower()],
            hazards=[consequence, component],
            recall_class="vehicle safety recall",
            event_date=item.get("ReportReceivedDate", ""),
            url="https://www.nhtsa.gov/recalls",
            description=item.get("Summary", ""),
            remedy=item.get("Remedy", ""),
            distribution=item.get("Notes", ""),
            metadata={
                "raw_source": "nhtsa",
                "component": component,
                "make": make,
                "model": model,
                "model_year": model_year,
            },
        )


def configured_sources() -> list[SourceSpec]:
    return [
        CPSCRecallSource.spec,
        OpenFDAEnforcementSource("food").spec,
        OpenFDAEnforcementSource("device").spec,
        NHTSARecallSource.spec,
    ]
