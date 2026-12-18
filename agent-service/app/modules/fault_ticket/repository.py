from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import FaultCode, FaultTicket


class FaultTicketRepository:

    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_ticket(self, ticket: FaultTicket) -> FaultTicket:
        self.session.add(ticket)
        await self.session.flush()
        return ticket

    async def list_by_user(self, user_id: int) -> list[FaultTicket]:
        result = await self.session.scalars(
            select(FaultTicket)
            .where(FaultTicket.user_id == user_id)
            .order_by(FaultTicket.created_at.desc())
        )
        return list(result.all())

    async def get_by_ticket_no(
        self,
        ticket_no: str,
        user_id: int | None = None,
    ) -> FaultTicket | None:
        conditions = [FaultTicket.ticket_no.ilike(ticket_no)]
        if user_id is not None:
            conditions.append(FaultTicket.user_id == user_id)
        result = await self.session.scalars(
            select(FaultTicket).where(*conditions).limit(1)
        )
        return result.first()

    async def find_fault_codes(
        self,
        code: str | None = None,
        keyword: str | None = None,
        model_id: int | None = None,
        limit: int = 10,
    ) -> list[FaultCode]:
        conditions = []
        if model_id is not None:
            conditions.append(
                or_(FaultCode.model_id.is_(None), FaultCode.model_id == model_id)
            )
        if code:
            conditions.append(FaultCode.code.ilike(f"%{code.strip()}%"))
        if keyword:
            like = f"%{keyword.strip()}%"
            conditions.append(
                FaultCode.title.ilike(like)
                | FaultCode.cause.ilike(like)
                | FaultCode.suggestion.ilike(like)
            )
        result = await self.session.scalars(
            select(FaultCode)
            .where(*conditions)
            .order_by(FaultCode.id.asc())
            .limit(limit)
        )
        return list(result.all())
