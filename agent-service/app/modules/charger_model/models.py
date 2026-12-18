from decimal import Decimal

from sqlalchemy import ARRAY, BigInteger, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.common.models import Base, CreateAtMixin, UpdateAtMixin


class ChargerModel(Base, CreateAtMixin, UpdateAtMixin):
    """充电桩型号"""

    __tablename__ = "charger_models"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    model_code: Mapped[str] = mapped_column(String(80), unique=True)
    category: Mapped[str] = mapped_column(String(30))
    rated_power_kw: Mapped[Decimal] = mapped_column(Numeric(8, 2))
    connector_types: Mapped[list[str]] = mapped_column(
        ARRAY(Text),
        default=list,
    )
    input_voltage: Mapped[str] = mapped_column(String(120))
    phases: Mapped[str] = mapped_column(String(50))
    ip_rating: Mapped[str | None] = mapped_column(String(30))
    dimensions: Mapped[str | None] = mapped_column(String(120))
    weight_kg: Mapped[Decimal | None] = mapped_column(Numeric(8, 2))
    features: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    scenarios: Mapped[str | None] = mapped_column(String(300))
    reference_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    description: Mapped[str | None] = mapped_column(Text)
    datasheet_name: Mapped[str | None] = mapped_column(String(300))
    image_url: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(
        String(30),
        default="active",
        server_default="active",
    )
