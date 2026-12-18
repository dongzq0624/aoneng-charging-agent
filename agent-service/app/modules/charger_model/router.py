from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import ChargerModelResponse
from .service import ChargerModelService

router = APIRouter(prefix="/api/v1/charger-models", tags=["充电桩型号接口"])


def get_charger_model_service(
    session: AsyncSession = Depends(get_session),
) -> ChargerModelService:
    return ChargerModelService(session)


@router.get("", response_model=list[ChargerModelResponse])
async def list_charger_models(
    standard: str | None = None,
    category: str | None = None,
    connector_type: str | None = None,
    power_min: Decimal | None = None,
    power_max: Decimal | None = None,
    scenario: str | None = None,
    keyword: str | None = Query(default=None),
    service: ChargerModelService = Depends(get_charger_model_service),
):
    return await service.list_models(
        standard=standard,
        category=category,
        connector_type=connector_type,
        power_min=power_min,
        power_max=power_max,
        scenario=scenario,
        keyword=keyword,
    )


@router.get("/{model_id}", response_model=ChargerModelResponse)
async def get_charger_model(
    model_id: int,
    service: ChargerModelService = Depends(get_charger_model_service),
):
    model = await service.get_model(model_id)
    if model is None:
        raise HTTPException(status_code=404, detail="充电桩型号不存在")
    return model
