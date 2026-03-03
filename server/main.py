from __future__ import annotations

from fastapi import FastAPI

from server.adapters.auth_controller import AuthController
from server.adapters.datasets_insights_controller import DatasetsInsightsController
from server.adapters.routes_auth import router as auth_router
from server.adapters.routes_profitability import router as profitability_router
from server.adapters.routes_datasets import router as datasets_router
from server.config import settings
from server.logic.auth_service import AuthService
from server.logic.datasets_insights_service import DatasetsInsightsService
from server.repositories.auth_repository import AuthRepository
from server.repositories.datasets_insights_repository import DatasetsInsightsRepository
from server.repositories.datasource import LocalFileSource
from server.repositories.repository import Repository
from server.repositories.profitability_data_repository import ProfitabilityDataRepository
from server.logic.profitability_service import ProfitabilityService
from server.adapters.profitability_controller import ProfitabilityController
from fastapi.responses import RedirectResponse
from fastapi.middleware.cors import CORSMiddleware


def create_app() -> FastAPI:
    app = FastAPI(
        title="Profitability API",
        version="0.3.0",
        description=(
            "API for profitability analytics (top products, top brands, and loss-makers) "
            "computed from Sales/Purchases datasets, with optional freight allocation and excise handling."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        contact={
            "name": "Profitability API",
        },
        license_info={
            "name": "Proprietary",
        },
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )


    source = LocalFileSource(base_dir=settings.DATA_DIR)
    raw_repo = Repository(source=source)
    profit_repo = ProfitabilityDataRepository(raw=raw_repo)
    service = ProfitabilityService(repo=profit_repo)
    controller = ProfitabilityController(service=service)

    app.state.profitability_controller = controller

    auth_repo = AuthRepository()
    auth_service = AuthService(repo=auth_repo)
    app.state.auth_controller = AuthController(service=auth_service)
    app.include_router(auth_router)

    app.include_router(profitability_router)

    datasets_repo = DatasetsInsightsRepository(raw=raw_repo)
    datasets_service = DatasetsInsightsService(repo=datasets_repo)
    datasets_controller = DatasetsInsightsController(service=datasets_service)
    app.state.datasets_controller = datasets_controller

    app.include_router(datasets_router)

    @app.get(
        "/health",
        tags=["system"],
        summary="Health check",
        description="Simple health endpoint to validate the service is running.",
    )
    def health():
        return {"status": "ok", "data_dir": str(settings.DATA_DIR)}

    @app.get("/", include_in_schema=False)
    def root():
        return RedirectResponse(url="/docs")

    return app

app = create_app()