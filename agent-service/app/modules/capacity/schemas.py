from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


TransformerType = Literal["dedicated", "shared"]


class CapacityCalculationRequest(BaseModel):
    scene_code: str = Field(min_length=1, max_length=50)
    transformer_capacity_kva: float
    transformer_type: TransformerType = "dedicated"
    fixed_load_kw: float = 0
    parking_space_count: int | None = None
    charger_powers_kw: list[float] = Field(default_factory=list)
    simultaneity_factor: float | None = None
    power_factor: float | None = None
    load_rate: float | None = None
    charger_efficiency: float | None = None


class ScenarioConfigResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    code: str
    name: str
    description: str
    simultaneity_factor: float
    power_factor: float
    load_rate: float
    charger_efficiency: float
    fixed_load_power_factor: float
    default_charger_power_kw: float
    min_transformer_kva: float
    max_transformer_kva: float
    sort_order: int
    enabled: bool


class ScenarioConfigUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    description: str | None = Field(default=None, min_length=1, max_length=300)
    simultaneity_factor: float | None = None
    power_factor: float | None = None
    load_rate: float | None = None
    charger_efficiency: float | None = None
    fixed_load_power_factor: float | None = None
    default_charger_power_kw: float | None = None
    min_transformer_kva: float | None = None
    max_transformer_kva: float | None = None
    sort_order: int | None = None
    enabled: bool | None = None


class CapacityInputSummary(BaseModel):
    transformer_capacity_kva: float
    transformer_type: TransformerType
    fixed_load_kw: float
    parking_space_count: int | None
    charger_powers_kw: list[float]


class CapacityParameters(BaseModel):
    simultaneity_factor: float
    power_factor: float
    load_rate: float
    charger_efficiency: float
    fixed_load_power_factor: float


class BaseCapacitySummary(BaseModel):
    transformer_capacity_kva: float
    usable_capacity_kva: float
    fixed_load_capacity_kva: float
    available_capacity_kva: float


class CapacityCalculationResult(BaseModel):
    installable_count: int
    transformer_capacity_kva: float
    usable_capacity_kva: float
    fixed_load_capacity_kva: float
    available_capacity_kva: float
    unit_required_capacity_kva: float
    total_charger_demand_kva: float
    remaining_capacity_kva: float
    installed_power_kw: float
    capacity_utilization_percent: float
    transformer_load_rate_percent: float


class SchemeTier(BaseModel):
    charger_power_kw: float
    unit_required_capacity_kva: float
    count: int
    demand_capacity_kva: float


class CalculationStep(BaseModel):
    order: int
    title: str
    formula: str
    substitution: str
    result: str
    unit: str | None = None
    description: str


class CapacityScheme(BaseModel):
    strategy_code: str
    strategy_name: str
    description: str
    recommended: bool
    tiers: list[SchemeTier]
    installable_count: int
    installed_power_kw: float
    total_charger_demand_kva: float
    remaining_capacity_kva: float
    capacity_utilization_percent: float
    transformer_load_rate_percent: float
    parking_space_count: int | None
    occupied_spaces: int
    remaining_spaces: int | None
    parking_limited: bool
    steps: list[CalculationStep]


class CapacityCalculationResponse(BaseModel):
    scene: ScenarioConfigResponse
    inputs: CapacityInputSummary
    parameters: CapacityParameters
    base_capacity: BaseCapacitySummary
    schemes: list[CapacityScheme]
    warnings: list[str]
    assumptions: list[str]
