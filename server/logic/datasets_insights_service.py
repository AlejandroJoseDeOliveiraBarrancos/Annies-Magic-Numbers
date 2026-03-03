from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from server.cache.redis_client import (
    get_redis,
    make_cache_key,
    cache_get_json,
    cache_set_json,
    ttl_from_env,
)
from server.repositories.datasets_insights_repository import DatasetsInsightsRepository, Granularity
from server.repositories.profitability_models import (
    DatasetsOverviewResponse, DatasetCard, Chart, Series, XYPoint
)


@dataclass
class DatasetsInsightsService:
    repo: DatasetsInsightsRepository

    def __post_init__(self) -> None:
        self._redis = get_redis()
        self._ttl_overview = ttl_from_env("CACHE_TTL_DATASETS_OVERVIEW", 300)

    def overview(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        granularity: Granularity,
        top_k: int,
        subtract_excise: bool,
    ) -> DatasetsOverviewResponse:
        key = make_cache_key(
            "datasets:overview",
            {
                "start_date": start_date,
                "end_date": end_date,
                "granularity": str(granularity),
                "top_k": top_k,
                "subtract_excise": subtract_excise,
            },
        )

        cached = cache_get_json(self._redis, key)
        if cached is not None:
            return DatasetsOverviewResponse.from_cache(cached)

        smin, smax = self.repo.sales_date_range()
        pmin, pmax = self.repo.purchases_date_range()

        cards = [
            DatasetCard(
                name="sales",
                row_count=None,
                min_date=None if smin is None else smin.date().isoformat(),
                max_date=None if smax is None else smax.date().isoformat(),
                notes=[] if smin is not None else ["Sales dataset could not be read in chunks (empty iterator)."],
            ),
            DatasetCard(
                name="purchases",
                row_count=None,
                min_date=None if pmin is None else pmin.date().isoformat(),
                max_date=None if pmax is None else pmax.date().isoformat(),
                notes=[],
            ),
        ]

        sales_ts = self.repo.sales_timeseries(start_date, end_date, granularity, subtract_excise)
        purch_ts = self.repo.purchases_timeseries(start_date, end_date, granularity)
        cats = self.repo.top_categories_sales(start_date, end_date, subtract_excise, top_k=top_k)
        hist = self.repo.sales_price_histogram(start_date, end_date, bins=30)

        charts: list[Chart] = []

        charts.append(
            Chart(
                id="sales_revenue_timeseries",
                title="Sales revenue over time",
                kind="line",
                x_label="Date",
                y_label="Revenue",
                series=[Series(
                    name="Revenue",
                    points=[XYPoint(x=str(d.date()), y=float(v)) for d, v in zip(sales_ts["bucket"], sales_ts["revenue"])]
                )],
                meta={"unit": "currency"},
            )
        )

        charts.append(
            Chart(
                id="sales_units_timeseries",
                title="Units sold over time",
                kind="line",
                x_label="Date",
                y_label="Units",
                series=[Series(
                    name="Units",
                    points=[XYPoint(x=str(d.date()), y=float(v)) for d, v in zip(sales_ts["bucket"], sales_ts["units"])]
                )],
                meta={"unit": "units"},
            )
        )

        charts.append(
            Chart(
                id="purchases_dollars_timeseries",
                title="Purchases dollars over time",
                kind="line",
                x_label="Date",
                y_label="Dollars",
                series=[Series(
                    name="Purchases",
                    points=[XYPoint(x=str(d.date()), y=float(v)) for d, v in zip(purch_ts["bucket"], purch_ts["purchase_dollars"])]
                )],
                meta={"unit": "currency"},
            )
        )

        ts = cats["top_stores"]
        charts.append(
            Chart(
                id="top_stores",
                title=f"Top {top_k} stores by revenue",
                kind="bar",
                x_label="Store",
                y_label="Revenue",
                series=[Series(
                    name="Revenue",
                    points=[XYPoint(x=str(k), y=float(v)) for k, v in zip(ts["Store"], ts["revenue"])]
                )],
                meta={"unit": "currency"},
            )
        )

        tv = cats["top_vendors"]
        charts.append(
            Chart(
                id="top_vendors",
                title=f"Top {top_k} vendors by revenue",
                kind="bar",
                x_label="Vendor",
                y_label="Revenue",
                series=[Series(
                    name="Revenue",
                    points=[XYPoint(x=str(k), y=float(v)) for k, v in zip(tv["VendorName"], tv["revenue"])]
                )],
                meta={"unit": "currency"},
            )
        )

        bc = cats["by_classification"]
        charts.append(
            Chart(
                id="revenue_by_classification",
                title="Revenue by classification",
                kind="bar",
                x_label="Classification",
                y_label="Revenue",
                series=[Series(
                    name="Revenue",
                    points=[XYPoint(x=str(k), y=float(v)) for k, v in zip(bc["Classification"], bc["revenue"])]
                )],
                meta={"unit": "currency"},
            )
        )

        charts.append(
            Chart(
                id="sales_price_histogram",
                title="Sales price distribution",
                kind="histogram",
                x_label="Sales price (bin left)",
                y_label="Count",
                series=[Series(
                    name="Count",
                    points=[XYPoint(x=str(float(x)), y=float(y)) for x, y in zip(hist["bin_left"], hist["count"])]
                )],
                meta={"unit": "count"},
            )
        )

        resp = DatasetsOverviewResponse(
            start_date=start_date,
            end_date=end_date,
            granularity=granularity,
            cards=cards,
            charts=charts,
        )

        from dataclasses import asdict
        cache_set_json(self._redis, key, asdict(resp), self._ttl_overview)
        return resp