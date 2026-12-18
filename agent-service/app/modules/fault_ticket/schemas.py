from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FaultTicketCreate(BaseModel):
    """创建报修工单请求"""

    station_name: str | None = Field(default=None, description="站点名称")
    charger_code: str | None = Field(default=None, description="充电桩编号")
    model_id: int | None = Field(default=None, description="充电桩型号ID")
    fault_code: str | None = Field(default=None, description="故障码")
    symptom: str = Field(min_length=2, max_length=1000, description="故障现象")
    contact_phone: str | None = Field(default=None, max_length=40, description="联系电话")
    priority: str | None = Field(default=None, description="优先级")


class FaultTicketResponse(BaseModel):
    """报修工单响应"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_no: str
    user_id: int
    station_id: int | None = None
    charger_id: int | None = None
    model_id: int | None = None
    station_name: str | None = None
    charger_code: str | None = None
    fault_code: str | None = None
    symptom: str
    contact_phone: str | None = None
    status: str
    priority: str
    created_at: datetime
    updated_at: datetime


class FaultCodeResponse(BaseModel):
    """故障码响应"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    model_id: int | None = None
    title: str
    cause: str
    suggestion: str
    severity: str
