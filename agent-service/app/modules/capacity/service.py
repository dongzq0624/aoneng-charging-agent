from decimal import Decimal

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.logging import get_logger

from .configs import DEFAULT_SCENARIOS, default_scenarios
from .engine import CapacityValidationError, calculate_capacity
from .repository import CapacityConfigRepository
from .schemas import (
    CapacityCalculationRequest,
    CapacityCalculationResponse,
    ScenarioConfigResponse,
    ScenarioConfigUpdate,
)

logger = get_logger(__name__)


class CapacityService:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = CapacityConfigRepository(session)

    async def list_scenarios(self) -> list[ScenarioConfigResponse]:
        try:
            scenarios = await self.repository.list_scenarios()
            if scenarios:
                return scenarios
        except SQLAlchemyError as exc:
            logger.warning(f"读取容量测算场景配置失败，使用内置默认配置: {exc}")
            await self.session.rollback()
        return default_scenarios()

    async def update_scenario(
        self,
        code: str,
        payload: ScenarioConfigUpdate,
    ) -> ScenarioConfigResponse:
        values = payload.model_dump(exclude_unset=True, exclude_none=True)
        self._validate_scenario_update(values)
        try:
            scenario = await self.repository.get_scenario(code, include_disabled=True)
        except SQLAlchemyError as exc:
            logger.error(f"容量测算场景配置表不可用: {exc}")
            await self.session.rollback()
            raise CapacityValidationError("场景配置表不可用，请先初始化数据库配置表") from exc
        if scenario is None:
            raise CapacityValidationError(f"场景 {code} 不存在")
        updated = await self.repository.update_scenario(code, payload)
        if updated is None:
            raise CapacityValidationError(f"场景 {code} 更新失败")
        return updated

    async def calculate(
        self,
        request: CapacityCalculationRequest,
    ) -> CapacityCalculationResponse:
        scene = await self._get_scene(request.scene_code)
        return calculate_capacity(request, scene)

    async def _get_scene(self, code: str) -> ScenarioConfigResponse:
        try:
            scene = await self.repository.get_scenario(code)
            if scene is not None:
                return scene
        except SQLAlchemyError as exc:
            logger.warning(f"读取容量测算场景配置失败，使用内置默认配置: {exc}")
            await self.session.rollback()
        for item in default_scenarios():
            if item.code == code and item.enabled:
                return item
        raise CapacityValidationError(f"不支持的场景类型: {code}")

    @staticmethod
    def _validate_scenario_update(values: dict) -> None:
        if not values:
            return
        checks = [
            ("simultaneity_factor", Decimal("0"), Decimal("1"), "同时系数", False),
            ("power_factor", Decimal("0.7"), Decimal("1"), "功率因数", True),
            ("load_rate", Decimal("0"), Decimal("1"), "负荷率上限", False),
            ("charger_efficiency", Decimal("0.7"), Decimal("1"), "充电桩效率", True),
            ("fixed_load_power_factor", Decimal("0.7"), Decimal("1"), "固定负荷功率因数", True),
        ]
        for key, minimum, maximum, label, include_lower in checks:
            if key not in values:
                continue
            value = Decimal(str(values[key]))
            lower_ok = value >= minimum if include_lower else value > minimum
            if not lower_ok or value > maximum:
                if include_lower:
                    raise CapacityValidationError(f"{label}需在 {minimum} ~ {maximum} 之间")
                raise CapacityValidationError(
                    f"{label}需大于 {minimum} 且不超过 {maximum}"
                )
        if "default_charger_power_kw" in values and Decimal(
            str(values["default_charger_power_kw"])
        ) <= 0:
            raise CapacityValidationError("默认单桩功率必须大于 0 kW")
        min_kva = values.get("min_transformer_kva")
        max_kva = values.get("max_transformer_kva")
        if min_kva is not None and Decimal(str(min_kva)) <= 0:
            raise CapacityValidationError("最小变压器容量必须大于 0 kVA")
        if max_kva is not None and Decimal(str(max_kva)) <= 0:
            raise CapacityValidationError("最大变压器容量必须大于 0 kVA")
        if (
            min_kva is not None
            and max_kva is not None
            and Decimal(str(min_kva)) > Decimal(str(max_kva))
        ):
            raise CapacityValidationError("最小变压器容量不能大于最大变压器容量")
