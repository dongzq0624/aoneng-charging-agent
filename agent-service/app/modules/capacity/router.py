from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import (
    CapacityCalculationRequest,
    CapacityCalculationResponse,
    ScenarioConfigResponse,
    ScenarioConfigUpdate,
)
from .service import CapacityService

router = APIRouter(prefix="/api/v1/capacity", tags=["充电桩容量测算接口"])


def get_capacity_service(
    session: AsyncSession = Depends(get_session),
) -> CapacityService:
    return CapacityService(session)


@router.get("/scenarios", response_model=list[ScenarioConfigResponse])
async def list_scenarios(
    service: CapacityService = Depends(get_capacity_service),
):
    return await service.list_scenarios()


@router.patch("/scenarios/{code}", response_model=ScenarioConfigResponse)
async def update_scenario(
    code: str,
    payload: ScenarioConfigUpdate,
    service: CapacityService = Depends(get_capacity_service),
):
    return await service.update_scenario(code, payload)


@router.post("/calculate", response_model=CapacityCalculationResponse)
async def calculate_capacity(
    payload: CapacityCalculationRequest,
    service: CapacityService = Depends(get_capacity_service),
):
    return await service.calculate(payload)
