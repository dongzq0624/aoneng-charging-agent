from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.infra.database import get_session
from .schemas import FaultTicketCreate, FaultTicketResponse
from .service import FaultTicketService

router = APIRouter(prefix="/api/v1/fault-tickets", tags=["故障报修工单接口"])


def get_fault_ticket_service(
    session: AsyncSession = Depends(get_session),
) -> FaultTicketService:
    return FaultTicketService(session)


@router.get("", response_model=list[FaultTicketResponse])
async def list_tickets(
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: FaultTicketService = Depends(get_fault_ticket_service),
):
    return await service.list_user_tickets(user_id)


@router.post("", response_model=FaultTicketResponse)
async def create_ticket(
    request: FaultTicketCreate,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: FaultTicketService = Depends(get_fault_ticket_service),
):
    return await service.create_ticket(user_id, request)


@router.get("/{ticket_no}", response_model=FaultTicketResponse)
async def get_ticket(
    ticket_no: str,
    user_id: Annotated[int, Header(alias="x-user-id")],
    service: FaultTicketService = Depends(get_fault_ticket_service),
):
    ticket = await service.get_ticket(ticket_no, user_id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="报修工单不存在")
    return ticket
