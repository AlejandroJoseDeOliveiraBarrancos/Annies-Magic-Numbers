from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Optional, Literal

from fastapi import APIRouter, Request, Query, Depends

from server.repositories.profitability_models import (
    TopProductsResponse,
    TopBrandsResponse,
    LossMakersResponse,
)
from server.adapters.profitability_controller import ProfitabilityController
from server.adapters.deps import get_current_user

router = APIRouter(prefix="/profitability", tags=["profitability"])

ProductKey = Literal["inventory_id", "brand_desc_size"]
LossLevel = Literal["product", "brand"]


def _to_jsonable(x):
    if is_dataclass(x):
        return asdict(x)
    return x


def _controller(request: Request) -> ProfitabilityController:
    return request.app.state.profitability_controller


@router.get(
    "/top-products",
    response_model=TopProductsResponse,
    summary="Top products by profit (and margin)",
)
def top_products(
    request: Request,
    _user=Depends(get_current_user),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    product_key: ProductKey = Query(default="inventory_id"),
    top_n: int = Query(default=10, ge=1, le=1000),
    subtract_excise: bool = Query(default=False),
    include_freight: bool = Query(default=False),
    min_revenue: float = Query(default=0.0, ge=0.0),
    use_purchase_prices_fallback: bool = Query(default=True),
):
    c = _controller(request)
    out = c.top_products(
        start_date=start_date,
        end_date=end_date,
        product_key=product_key,
        top_n=top_n,
        subtract_excise=subtract_excise,
        include_freight=include_freight,
        min_revenue=min_revenue,
        use_purchase_prices_fallback=use_purchase_prices_fallback,
    )
    return _to_jsonable(out)


@router.get(
    "/top-brands",
    response_model=TopBrandsResponse,
    summary="Top brands by profit (and margin)",
)
def top_brands(
    request: Request,
    _user=Depends(get_current_user),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    top_n: int = Query(default=10, ge=1, le=1000),
    subtract_excise: bool = Query(default=False),
    include_freight: bool = Query(default=False),
    min_revenue: float = Query(default=0.0, ge=0.0),
    use_purchase_prices_fallback: bool = Query(default=True),
):
    c = _controller(request)
    out = c.top_brands(
        start_date=start_date,
        end_date=end_date,
        top_n=top_n,
        subtract_excise=subtract_excise,
        include_freight=include_freight,
        min_revenue=min_revenue,
        use_purchase_prices_fallback=use_purchase_prices_fallback,
    )
    return _to_jsonable(out)


@router.get(
    "/loss-makers",
    response_model=LossMakersResponse,
    summary="Brands/products to drop because they are losing money",
)
def loss_makers(
    request: Request,
    _user=Depends(get_current_user),
    level: LossLevel = Query(...),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    subtract_excise: bool = Query(default=False),
    include_freight: bool = Query(default=False),
    min_revenue: float = Query(default=0.0, ge=0.0),
    require_consistency: bool = Query(default=True),
    min_bad_months: int = Query(default=2, ge=1, le=24),
    use_purchase_prices_fallback: bool = Query(default=True),
):
    c = _controller(request)
    out = c.loss_makers(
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
    return _to_jsonable(out)