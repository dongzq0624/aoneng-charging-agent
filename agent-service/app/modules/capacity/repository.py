from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from .schemas import ScenarioConfigResponse, ScenarioConfigUpdate

SCENARIO_COLUMNS = """
    code, name, description, simultaneity_factor, power_factor, load_rate,
    charger_efficiency, fixed_load_power_factor, default_charger_power_kw,
    min_transformer_kva, max_transformer_kva, sort_order, enabled
"""

UPDATE_COLUMNS = {
    "name",
    "description",
    "simultaneity_factor",
    "power_factor",
    "load_rate",
    "charger_efficiency",
    "fixed_load_power_factor",
    "default_charger_power_kw",
    "min_transformer_kva",
    "max_transformer_kva",
    "sort_order",
    "enabled",
}


class CapacityConfigRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_scenarios(self) -> list[ScenarioConfigResponse]:
        result = await self.session.execute(
            text(
                f"SELECT {SCENARIO_COLUMNS} FROM capacity_scenario_configs "
                "WHERE enabled = TRUE ORDER BY sort_order ASC, code ASC"
            )
        )
        return [ScenarioConfigResponse.model_validate(dict(row)) for row in result.mappings().all()]

    async def list_all_scenarios(self) -> list[ScenarioConfigResponse]:
        result = await self.session.execute(
            text(
                f"SELECT {SCENARIO_COLUMNS} FROM capacity_scenario_configs "
                "ORDER BY sort_order ASC, code ASC"
            )
        )
        return [ScenarioConfigResponse.model_validate(dict(row)) for row in result.mappings().all()]

    async def get_scenario(self, code: str, include_disabled: bool = False) -> ScenarioConfigResponse | None:
        condition = "code = :code"
        if not include_disabled:
            condition += " AND enabled = TRUE"
        result = await self.session.execute(
            text(f"SELECT {SCENARIO_COLUMNS} FROM capacity_scenario_configs WHERE {condition}"),
            {"code": code},
        )
        row = result.mappings().first()
        return ScenarioConfigResponse.model_validate(dict(row)) if row else None

    async def update_scenario(
        self,
        code: str,
        payload: ScenarioConfigUpdate,
    ) -> ScenarioConfigResponse | None:
        values = payload.model_dump(exclude_unset=True, exclude_none=True)
        values = {key: value for key, value in values.items() if key in UPDATE_COLUMNS}
        if not values:
            return await self.get_scenario(code, include_disabled=True)
        assignments = ", ".join(f"{key} = :{key}" for key in values)
        values["code"] = code
        result = await self.session.execute(
            text(
                f"UPDATE capacity_scenario_configs SET {assignments}, "
                "updated_at = CURRENT_TIMESTAMP WHERE code = :code RETURNING " + SCENARIO_COLUMNS
            ),
            values,
        )
        row = result.mappings().first()
        await self.session.commit()
        return ScenarioConfigResponse.model_validate(dict(row)) if row else None
