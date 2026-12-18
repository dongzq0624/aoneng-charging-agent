from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Charger, Station


class StationRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_stations(
        self,
        city: str | None = None,
        keyword: str | None = None,
        connector_type: str | None = None,
        available_only: bool = False,
    ) -> list[Station]:
        query = (
            select(Station)
            .options(selectinload(Station.chargers), selectinload(Station.tariffs))
            .where(Station.status == "open")
        )
        if city:
            query = query.where(Station.city.ilike(f"%{city}%"))
        if keyword:
            like = f"%{keyword}%"
            query = query.where(
                Station.name.ilike(like)
                | Station.address.ilike(like)
                | Station.operator.ilike(like)
            )
        charger_conditions = []
        if connector_type:
            charger_conditions.append(Charger.connector_type.ilike(f"%{connector_type}%"))
        if available_only:
            charger_conditions.append(Charger.status == "idle")
        if charger_conditions:
            query = query.where(Station.chargers.any(and_(*charger_conditions)))

        query = query.order_by(Station.id.asc())
        result = await self.session.scalars(query)
        return list(result.all())

    async def get_station(self, station_id: int) -> Station | None:
        result = await self.session.scalars(
            select(Station)
            .options(selectinload(Station.chargers), selectinload(Station.tariffs))
            .where(Station.id == station_id)
        )
        return result.first()

    async def find_station_by_name(self, name: str) -> Station | None:
        result = await self.session.scalars(
            select(Station)
            .options(selectinload(Station.chargers), selectinload(Station.tariffs))
            .where(Station.name.ilike(f"%{name}%"))
            .order_by(Station.id.asc())
            .limit(1)
        )
        return result.first()

    async def find_charger_by_code(self, charger_code: str) -> Charger | None:
        result = await self.session.scalars(
            select(Charger).where(Charger.charger_code.ilike(charger_code))
        )
        return result.first()
