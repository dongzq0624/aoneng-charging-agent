from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import StationDetailResponse, StationResponse
from .service import StationService

router = APIRouter(prefix="/api/v1/stations", tags=["充电站接口"])


def get_station_service(
    session: AsyncSession = Depends(get_session),
) -> StationService:
    return StationService(session)


@router.get("", response_model=list[StationResponse])
async def list_stations(
    city: str | None = None,
    keyword: str | None = None,
    connector_type: str | None = None,
    available_only: bool = False,
    service: StationService = Depends(get_station_service),
):
    return await service.list_stations(
        city=city,
        keyword=keyword,
        connector_type=connector_type,
        available_only=available_only,
    )


@router.get("/{station_id}", response_model=StationDetailResponse)
async def get_station_detail(
    station_id: int,
    service: StationService = Depends(get_station_service),
):
    station = await service.get_station_detail(station_id)
    if station is None:
        raise HTTPException(status_code=404, detail="充电站不存在")
    return station
