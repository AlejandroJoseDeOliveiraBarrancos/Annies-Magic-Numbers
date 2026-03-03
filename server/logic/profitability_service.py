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
from server.repositories.profitability_data_repository import ProfitabilityDataRepository, ProductKey, LossLevel
from server.repositories.profitability_models import (
    TopProductsResponse,
    TopBrandsResponse,
    LossMakersResponse,
)


@dataclass
class ProfitabilityService:
    repo: ProfitabilityDataRepository

    def __post_init__(self) -> None:
        self._redis = get_redis()
        self._ttl_top_products = ttl_from_env("CACHE_TTL_TOP_PRODUCTS", 6000)
        self._ttl_top_brands = ttl_from_env("CACHE_TTL_TOP_BRANDS", 6000)
        self._ttl_loss_makers = ttl_from_env("CACHE_TTL_LOSS_MAKERS", 6000)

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
        key = make_cache_key(
            "profitability:top_products",
            {
                "start_date": start_date,
                "end_date": end_date,
                "product_key": str(product_key),
                "top_n": top_n,
                "subtract_excise": subtract_excise,
                "include_freight": include_freight,
                "min_revenue": min_revenue,
                "use_purchase_prices_fallback": use_purchase_prices_fallback,
            },
        )

        cached = cache_get_json(self._redis, key)
        if cached is not None:
            return TopProductsResponse.from_cache(cached)

        meta, results = self.repo.top_products_profitability(
            start_date=start_date,
            end_date=end_date,
            product_key=product_key,
            top_n=top_n,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )

        resp = TopProductsResponse(meta=meta, results=results)
        cache_set_json(self._redis, key, resp.to_cache(), self._ttl_top_products)
        return resp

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
        key = make_cache_key(
            "profitability:top_brands",
            {
                "start_date": start_date,
                "end_date": end_date,
                "top_n": top_n,
                "subtract_excise": subtract_excise,
                "include_freight": include_freight,
                "min_revenue": min_revenue,
                "use_purchase_prices_fallback": use_purchase_prices_fallback,
            },
        )

        cached = cache_get_json(self._redis, key)
        if cached is not None:
            return TopBrandsResponse.from_cache(cached)

        meta, results = self.repo.top_brands_profitability(
            start_date=start_date,
            end_date=end_date,
            top_n=top_n,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
        )

        resp = TopBrandsResponse(meta=meta, results=results)
        cache_set_json(self._redis, key, resp.to_cache(), self._ttl_top_brands)
        return resp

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
        key = make_cache_key(
            "profitability:loss_makers",
            {
                "level": str(level),
                "start_date": start_date,
                "end_date": end_date,
                "subtract_excise": subtract_excise,
                "include_freight": include_freight,
                "min_revenue": min_revenue,
                "require_consistency": require_consistency,
                "min_bad_months": min_bad_months,
                "use_purchase_prices_fallback": use_purchase_prices_fallback,
            },
        )

        cached = cache_get_json(self._redis, key)
        if cached is not None:
            return LossMakersResponse.from_cache(cached)

        meta, results = self.repo.loss_makers_recommendations(
            level=level,
            start_date=start_date,
            end_date=end_date,
            subtract_excise=subtract_excise,
            include_freight=include_freight,
            min_revenue=min_revenue,
            use_purchase_prices_fallback=use_purchase_prices_fallback,
            require_consistency=require_consistency,
            min_bad_months=min_bad_months,
        )

        resp = LossMakersResponse(meta=meta, results=results)
        cache_set_json(self._redis, key, resp.to_cache(), self._ttl_loss_makers)
        return resp