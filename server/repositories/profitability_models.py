from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Optional, Literal, List, Dict

EntityLevel = Literal["product", "brand"]
ProductKey = Literal["inventory_id", "brand_desc_size"]
Granularity = Literal["day", "week", "month"]

@dataclass(frozen=True)
class DatasetCard:
    name: str
    row_count: Optional[int]
    min_date: Optional[str]
    max_date: Optional[str]
    notes: List[str]

@dataclass(frozen=True)
class XYPoint:
    x: str
    y: float

@dataclass(frozen=True)
class Series:
    name: str
    points: List[XYPoint]

@dataclass(frozen=True)
class Chart:
    id: str
    title: str
    kind: Literal["line", "bar", "stacked_bar", "histogram"]
    x_label: str
    y_label: str
    series: List[Series]
    meta: Dict[str, str]

@dataclass(frozen=True)
class DatasetsOverviewResponse:
    start_date: Optional[str]
    end_date: Optional[str]
    granularity: Granularity
    cards: List[DatasetCard]
    charts: List[Chart]

    @classmethod
    def from_cache(cls, d: Dict[str, Any]) -> DatasetsOverviewResponse:
        cards = [
            DatasetCard(
                name=c["name"],
                row_count=c.get("row_count"),
                min_date=c.get("min_date"),
                max_date=c.get("max_date"),
                notes=list(c.get("notes", [])),
            )
            for c in d["cards"]
        ]
        charts = []
        for ch in d["charts"]:
            series_list = [
                Series(
                    name=s["name"],
                    points=[XYPoint(x=p["x"], y=float(p["y"])) for p in s["points"]],
                )
                for s in ch["series"]
            ]
            charts.append(
                Chart(
                    id=ch["id"],
                    title=ch["title"],
                    kind=ch["kind"],
                    x_label=ch["x_label"],
                    y_label=ch["y_label"],
                    series=series_list,
                    meta=dict(ch.get("meta", {})),
                )
            )
        return cls(
            start_date=d.get("start_date"),
            end_date=d.get("end_date"),
            granularity=d["granularity"],
            cards=cards,
            charts=charts,
        )


@dataclass(frozen=True)
class DataCoverage:
    sales_min_date: Optional[str]
    sales_max_date: Optional[str]
    purchases_min_date: Optional[str]
    purchases_max_date: Optional[str]
    notes: List[str]

@dataclass(frozen=True)
class ComputationMeta:
    start_date: Optional[str]
    end_date: Optional[str]
    include_freight: bool
    subtract_excise: bool
    product_key: Optional[ProductKey]
    data_coverage: DataCoverage
    dataset_version: Optional[str] = None


@dataclass(frozen=True)
class TopProductProfitability:
    inventory_id: str
    brand: int
    description: str
    size: str

    revenue: float
    cogs: float
    profit: float
    margin_pct: Optional[float]
    units_sold: int


@dataclass(frozen=True)
class TopBrandProfitability:
    brand: int
    revenue: float
    cogs: float
    profit: float
    margin_pct: Optional[float]
    units_sold: int
    description: Optional[str] = None

@dataclass(frozen=True)
class LossMakerRecommendation:
    id: str
    profit: float
    margin_pct: Optional[float]
    bad_months: int
    reason: str

    brand: Optional[int] = None
    description: Optional[str] = None
    size: Optional[str] = None

@dataclass(frozen=True)
class TopProductsResponse:
    meta: ComputationMeta
    results: List[TopProductProfitability]

    def to_cache(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_cache(cls, d: Dict[str, Any]) -> TopProductsResponse:
        meta = _computation_meta_from_dict(d["meta"])
        results = [
            TopProductProfitability(
                inventory_id=str(r["inventory_id"]),
                brand=int(r["brand"]),
                description=str(r.get("description", "")),
                size=str(r.get("size", "")),
                revenue=float(r["revenue"]),
                cogs=float(r["cogs"]),
                profit=float(r["profit"]),
                margin_pct=float(r["margin_pct"]) if r.get("margin_pct") is not None else None,
                units_sold=int(r["units_sold"]),
            )
            for r in d["results"]
        ]
        return cls(meta=meta, results=results)


@dataclass(frozen=True)
class TopBrandsResponse:
    meta: ComputationMeta
    results: List[TopBrandProfitability]

    def to_cache(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_cache(cls, d: Dict[str, Any]) -> TopBrandsResponse:
        meta = _computation_meta_from_dict(d["meta"])
        results = [
            TopBrandProfitability(
                brand=int(r["brand"]),
                revenue=float(r["revenue"]),
                cogs=float(r["cogs"]),
                profit=float(r["profit"]),
                margin_pct=float(r["margin_pct"]) if r.get("margin_pct") is not None else None,
                units_sold=int(r["units_sold"]),
                description=r.get("description"),
            )
            for r in d["results"]
        ]
        return cls(meta=meta, results=results)


@dataclass(frozen=True)
class LossMakersResponse:
    meta: ComputationMeta
    results: List[LossMakerRecommendation]

    def to_cache(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_cache(cls, d: Dict[str, Any]) -> LossMakersResponse:
        meta = _computation_meta_from_dict(d["meta"])
        results = [
            LossMakerRecommendation(
                id=r["id"],
                profit=float(r["profit"]),
                margin_pct=float(r["margin_pct"]) if r.get("margin_pct") is not None else None,
                bad_months=int(r["bad_months"]),
                reason=r["reason"],
                brand=int(r["brand"]) if r.get("brand") is not None else None,
                description=r.get("description"),
                size=r.get("size"),
            )
            for r in d["results"]
        ]
        return cls(meta=meta, results=results)


def _data_coverage_from_dict(d: Dict[str, Any]) -> DataCoverage:
    return DataCoverage(
        sales_min_date=d.get("sales_min_date"),
        sales_max_date=d.get("sales_max_date"),
        purchases_min_date=d.get("purchases_min_date"),
        purchases_max_date=d.get("purchases_max_date"),
        notes=list(d.get("notes", [])),
    )


def _computation_meta_from_dict(d: Dict[str, Any]) -> ComputationMeta:
    return ComputationMeta(
        start_date=d.get("start_date"),
        end_date=d.get("end_date"),
        include_freight=bool(d.get("include_freight", False)),
        subtract_excise=bool(d.get("subtract_excise", False)),
        product_key=d.get("product_key"),
        data_coverage=_data_coverage_from_dict(d["data_coverage"]),
        dataset_version=d.get("dataset_version"),
    )