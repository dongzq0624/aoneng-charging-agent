from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from .models import Charger, Station, Tariff
from .repository import StationRepository
from .schemas import (
    ChargerResponse,
    StationDetailResponse,
    StationResponse,
    TariffResponse,
)


class StationService:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = StationRepository(session)

    async def list_stations(
        self,
        city: str | None = None,
        keyword: str | None = None,
        connector_type: str | None = None,
        available_only: bool = False,
    ) -> list[StationResponse]:
        stations = await self.repository.list_stations(
            city=city,
            keyword=keyword,
            connector_type=connector_type,
            available_only=available_only,
        )
        return [self._to_response(station) for station in stations]

    async def get_station_detail(self, station_id: int) -> StationDetailResponse | None:
        station = await self.repository.get_station(station_id)
        if station is None:
            return None
        base = self._to_response(station)
        return StationDetailResponse(
            **base.model_dump(),
            chargers=[ChargerResponse.model_validate(item) for item in station.chargers],
            tariffs=[TariffResponse.model_validate(item) for item in station.tariffs],
        )

    async def estimate_cost(self, station_id: int, kwh: Decimal) -> dict | None:
        station = await self.repository.get_station(station_id)
        if station is None:
            return None
        items = []
        for tariff in station.tariffs:
            unit_price = Decimal(tariff.electricity_fee) + Decimal(tariff.service_fee)
            total = (unit_price * kwh).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            items.append(
                {
                    "period": tariff.period,
                    "time_range": tariff.time_range,
                    "electricity_fee": str(tariff.electricity_fee),
                    "service_fee": str(tariff.service_fee),
                    "unit_price": str(unit_price),
                    "amount": str(total),
                }
            )
        return {
            "station_id": station.id,
            "station_name": station.name,
            "kwh": str(kwh),
            "items": items,
        }

    async def find_station_by_name(self, name: str) -> Station | None:
        return await self.repository.find_station_by_name(name)

    async def find_charger_by_code(self, charger_code: str) -> Charger | None:
        return await self.repository.find_charger_by_code(charger_code)

    @staticmethod
    def _to_response(station: Station) -> StationResponse:
        total = len(station.chargers)
        available = sum(1 for item in station.chargers if item.status == "idle")
        return StationResponse(
            id=station.id,
            name=station.name,
            city=station.city,
            address=station.address,
            longitude=station.longitude,
            latitude=station.latitude,
            operator=station.operator,
            open_hours=station.open_hours,
            status=station.status,
            total_chargers=total,
            available_chargers=available,
        )
