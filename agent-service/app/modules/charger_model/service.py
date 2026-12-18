from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from .repository import ChargerModelRepository


class ChargerModelService:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = ChargerModelRepository(session)

    async def list_models(
        self,
        standard: str | None = None,
        category: str | None = None,
        connector_type: str | None = None,
        power_min: Decimal | None = None,
        power_max: Decimal | None = None,
        scenario: str | None = None,
        keyword: str | None = None,
    ):
        return await self.repository.list_models(
            standard=standard,
            category=category,
            connector_type=connector_type,
            power_min=power_min,
            power_max=power_max,
            scenario=scenario,
            keyword=keyword,
        )

    async def get_model(self, model_id: int):
        return await self.repository.get_by_id(model_id)
