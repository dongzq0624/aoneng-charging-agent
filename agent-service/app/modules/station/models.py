from datetime import date
from decimal import Decimal

from sqlalchemy import BigInteger, Date, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.common.models import Base, CreateAtMixin, UpdateAtMixin


class Station(Base, CreateAtMixin, UpdateAtMixin):
    """充电站"""

    __tablename__ = "stations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    city: Mapped[str] = mapped_column(String(80))
    address: Mapped[str] = mapped_column(String(300))
    longitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    latitude: Mapped[Decimal | None] = mapped_column(Numeric(10, 6))
    operator: Mapped[str | None] = mapped_column(String(120))
    open_hours: Mapped[str] = mapped_column(String(120), default="00:00-24:00")
    status: Mapped[str] = mapped_column(String(30), default="open")

    chargers: Mapped[list["Charger"]] = relationship(
        back_populates="station",
        lazy="selectin",
    )
    tariffs: Mapped[list["Tariff"]] = relationship(
        back_populates="station",
        lazy="selectin",
    )


class Charger(Base, CreateAtMixin, UpdateAtMixin):
    """充电桩设备"""

    __tablename__ = "chargers"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"))
    charger_code: Mapped[str] = mapped_column(String(80), unique=True)
    model_id: Mapped[int | None] = mapped_column(ForeignKey("charger_models.id"))
    connector_type: Mapped[str] = mapped_column(String(50))
    max_power_kw: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    status: Mapped[str] = mapped_column(String(30), default="idle")

    station: Mapped[Station] = relationship(back_populates="chargers")


class Tariff(Base, CreateAtMixin):
    """站点分时电价"""

    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    station_id: Mapped[int] = mapped_column(ForeignKey("stations.id"))
    period: Mapped[str] = mapped_column(String(30))
    time_range: Mapped[str] = mapped_column(String(120))
    electricity_fee: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    service_fee: Mapped[Decimal] = mapped_column(Numeric(10, 4))
    effective_from: Mapped[date] = mapped_column(Date)

    station: Mapped[Station] = relationship(back_populates="tariffs")
