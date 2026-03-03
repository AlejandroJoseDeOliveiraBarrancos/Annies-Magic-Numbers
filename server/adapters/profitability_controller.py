from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Literal

from server.logic.profitability_service import ProfitabilityService
from server.repositories.profitability_models import TopProductsResponse, TopBrandsResponse, LossMakersResponse

ProductKey = Literal["inventory_id", "brand_desc_size"]
LossLevel = Literal["product", "brand"]

@dataclass
class ProfitabilityController:
    service: ProfitabilityService

    def top_products(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        product_key: ProductKey,
        top_n: int,
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
    ) -> TopProductsResponse:
        return self.service.top_products(
            start_date=start_date,
            end_date=end_date,
            product_key=product_key,
            top_n=top_n,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )

    def top_brands(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        top_n: int,
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        use_purchase_prices_fallback: bool,
    ) -> TopBrandsResponse:
        return self.service.top_brands(
            start_date=start_date,
            end_date=end_date,
            top_n=top_n,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )

    def loss_makers(
        self,
        level: LossLevel,
        start_date: Optional[str],
        end_date: Optional[str],
        subtract_excise: bool,
        include_freight: bool,
        min_revenue: float,
        require_consistency: bool,
        min_bad_months: int,
        use_purchase_prices_fallback: bool,
    ) -> LossMakersResponse:
        return self.service.loss_makers(
            level=level,
            start_date=start_date,
            end_date=end_date,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            require_consistency=require_consistency,
            min_bad_months=min_bad_months,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )