from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ChargerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    station_id: int
    charger_code: str
    model_id: int | None = None
    connector_type: str
    max_power_kw: Decimal
    status: str


class TariffResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    station_id: int
    period: str
    time_range: str
    electricity_fee: Decimal
    service_fee: Decimal
    effective_from: date


class StationResponse(BaseModel):
    id: int
    name: str
    city: str
    address: str
    longitude: Decimal | None = None
    latitude: Decimal | None = None
    operator: str | None = None
    open_hours: str
    status: str
    total_chargers: int = 0
    available_chargers: int = 0


class StationDetailResponse(StationResponse):
    chargers: list[ChargerResponse] = []
    tariffs: list[TariffResponse] = []
