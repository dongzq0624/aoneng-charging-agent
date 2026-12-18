from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import ChargerModel


class ChargerModelRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_models(
        self,
        standard: str | None = None,
        category: str | None = None,
        connector_type: str | None = None,
        power_min: Decimal | None = None,
        power_max: Decimal | None = None,
        scenario: str | None = None,
        keyword: str | None = None,
    ) -> list[ChargerModel]:
        conditions = [ChargerModel.status == "active"]
        if standard == "欧标":
            conditions.append(ChargerModel.name.ilike("%欧标%"))
        elif standard == "美标":
            conditions.append(ChargerModel.name.ilike("%美标%"))
        elif standard == "国标":
            conditions.append(
                ~ChargerModel.name.ilike("%欧标%") & ~ChargerModel.name.ilike("%美标%")
            )
        elif standard:
            conditions.append(ChargerModel.name.ilike(f"%{standard}%"))
        if category:
            conditions.append(ChargerModel.category == category)
        if connector_type:
            conditions.append(
                func.array_to_string(ChargerModel.connector_types, ",").ilike(
                    f"%{connector_type}%"
                )
            )
        if power_min is not None:
            conditions.append(ChargerModel.rated_power_kw >= power_min)
        if power_max is not None:
            conditions.append(ChargerModel.rated_power_kw <= power_max)
        if scenario:
            conditions.append(ChargerModel.scenarios.ilike(f"%{scenario}%"))
        if keyword:
            like = f"%{keyword}%"
            conditions.append(
                ChargerModel.name.ilike(like)
                | ChargerModel.model_code.ilike(like)
                | ChargerModel.description.ilike(like)
                | ChargerModel.scenarios.ilike(like)
            )

        result = await self.session.scalars(
            select(ChargerModel)
            .where(*conditions)
            .order_by(ChargerModel.rated_power_kw.asc(), ChargerModel.id.asc())
        )
        return list(result.all())

    async def get_by_id(self, model_id: int) -> ChargerModel | None:
        return await self.session.get(ChargerModel, model_id)
