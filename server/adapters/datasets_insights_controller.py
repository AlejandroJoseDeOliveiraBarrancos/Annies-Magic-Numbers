from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from server.logic.datasets_insights_service import DatasetsInsightsService
from server.repositories.datasets_insights_repository import Granularity
from server.repositories.profitability_models import DatasetsOverviewResponse

@dataclass
class DatasetsInsightsController:
    service: DatasetsInsightsService

    def overview(
        self,
        start_date: Optional[str],
        end_date: Optional[str],
        granularity: Granularity,
        top_k: int,
        subtract_excise: bool,
    ) -> DatasetsOverviewResponse:
        return self.service.overview(
            start_date=start_date,
            end_date=end_date,
            granularity=granularity,
            top_k=top_k,
            subtract_excise=subtract_excise,
        )