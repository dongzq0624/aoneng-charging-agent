import secrets
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.station.repository import StationRepository
from .models import FaultCode, FaultTicket
from .repository import FaultTicketRepository
from .schemas import FaultTicketCreate


class FaultTicketService:

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repository = FaultTicketRepository(session)
        self.station_repository = StationRepository(session)

    async def create_ticket(self, user_id: int, data: FaultTicketCreate) -> FaultTicket:
        station_id = None
        charger_id = None
        model_id = data.model_id

        if data.station_name:
            station = await self.station_repository.find_station_by_name(data.station_name)
            if station is not None:
                station_id = station.id
        station_name = data.station_name
        if data.charger_code:
            charger = await self.station_repository.find_charger_by_code(data.charger_code)
            if charger is not None:
                charger_id = charger.id
                station_id = station_id or charger.station_id
                model_id = model_id or charger.model_id
                if not station_name:
                    station = await self.station_repository.get_station(charger.station_id)
                    if station is not None:
                        station_name = station.name
        if data.station_name and station_id is None:
            station = await self.station_repository.find_station_by_name(data.station_name)
            if station is not None:
                station_name = station.name

        ticket = FaultTicket(
            ticket_no=self._generate_ticket_no(),
            user_id=user_id,
            station_id=station_id,
            charger_id=charger_id,
            model_id=model_id,
            station_name=station_name,
            charger_code=data.charger_code,
            fault_code=data.fault_code.upper().strip() if data.fault_code else None,
            symptom=data.symptom.strip(),
            contact_phone=data.contact_phone,
            status="submitted",
            priority=data.priority or "medium",
        )
        try:
            await self.repository.add_ticket(ticket)
            await self.session.commit()
        except Exception:
            await self.session.rollback()
            raise
        await self.session.refresh(ticket)
        return ticket

    async def list_user_tickets(self, user_id: int) -> list[FaultTicket]:
        return await self.repository.list_by_user(user_id)

    async def get_ticket(
        self,
        ticket_no: str,
        user_id: int | None = None,
    ) -> FaultTicket | None:
        return await self.repository.get_by_ticket_no(ticket_no, user_id)

    async def lookup_fault_codes(
        self,
        code: str | None = None,
        keyword: str | None = None,
        model_id: int | None = None,
        limit: int = 10,
    ) -> list[FaultCode]:
        return await self.repository.find_fault_codes(
            code=code,
            keyword=keyword,
            model_id=model_id,
            limit=limit,
        )

    @staticmethod
    def _generate_ticket_no() -> str:
        suffix = secrets.randbelow(9000) + 1000
        return f"FT{datetime.now():%Y%m%d%H%M%S}{suffix}"
