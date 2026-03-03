from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Optional, Literal

from fastapi import APIRouter, Request, Query, Depends

from server.repositories.datasets_insights_repository import Granularity
from server.repositories.profitability_models import DatasetsOverviewResponse
from server.adapters.datasets_insights_controller import DatasetsInsightsController
from server.adapters.deps import get_current_user

router = APIRouter(prefix="/datasets", tags=["datasets"])

def _to_jsonable(x):
    if is_dataclass(x):
        return asdict(x)
    return x

def _controller(request: Request) -> DatasetsInsightsController:
    return request.app.state.datasets_controller

@router.get(
    "/overview",
    response_model=DatasetsOverviewResponse,
    summary="High-level dataset insights for dashboards (charts + cards)",
)
def overview(
    request: Request,
    _user=Depends(get_current_user),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
    granularity: Granularity = Query(default="month"),
    top_k: int = Query(default=10, ge=1, le=50),
    subtract_excise: bool = Query(default=False),
):
    c = _controller(request)
    out = c.overview(
        start_date=start_date,
        end_date=end_date,
        granularity=granularity,
        top_k=top_k,
        subtract_excise=subtract_excise,
    )
    return _to_jsonable(out)