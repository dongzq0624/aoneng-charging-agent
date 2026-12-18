from decimal import Decimal

from pydantic import BaseModel, ConfigDict, field_validator


class ChargerModelResponse(BaseModel):
    """充电桩型号响应"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    model_code: str
    category: str
    rated_power_kw: Decimal
    connector_types: list[str]
    input_voltage: str
    phases: str
    ip_rating: str | None = None
    dimensions: str | None = None
    weight_kg: Decimal | None = None
    features: list[str]
    scenarios: str | None = None
    reference_price: Decimal | None = None
    description: str | None = None
    datasheet_name: str | None = None
    image_url: str | None = None
    status: str

    @field_validator("connector_types", "features", mode="before")
    @classmethod
    def normalize_list(cls, value: list[str] | None) -> list[str]:
        return value or []
