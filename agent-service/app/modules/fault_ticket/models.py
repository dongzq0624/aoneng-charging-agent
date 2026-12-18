from sqlalchemy import BigInteger, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreateAtMixin, UpdateAtMixin


class FaultCode(Base, CreateAtMixin):
    """故障码字典"""

    __tablename__ = "fault_codes"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(40))
    model_id: Mapped[int | None] = mapped_column(ForeignKey("charger_models.id"))
    title: Mapped[str] = mapped_column(String(200))
    cause: Mapped[str] = mapped_column(Text)
    suggestion: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(30), default="medium")


class FaultTicket(Base, CreateAtMixin, UpdateAtMixin):
    """故障报修工单"""

    __tablename__ = "fault_tickets"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    ticket_no: Mapped[str] = mapped_column(String(60), unique=True)
    user_id: Mapped[int] = mapped_column(BigInteger)
    station_id: Mapped[int | None] = mapped_column(ForeignKey("stations.id"))
    charger_id: Mapped[int | None] = mapped_column(ForeignKey("chargers.id"))
    model_id: Mapped[int | None] = mapped_column(ForeignKey("charger_models.id"))
    station_name: Mapped[str | None] = mapped_column(String(200))
    charger_code: Mapped[str | None] = mapped_column(String(80))
    fault_code: Mapped[str | None] = mapped_column(String(40))
    symptom: Mapped[str] = mapped_column(Text)
    contact_phone: Mapped[str | None] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30), default="submitted")
    priority: Mapped[str] = mapped_column(String(20), default="medium")
