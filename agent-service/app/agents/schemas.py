from typing import Literal

from langgraph.graph import MessagesState
from pydantic import BaseModel, Field

# 路由意图常量
Intent = Literal[
    "product_select",
    "station_service",
    "fault_repair",
    "human_handoff",
    "chitchat",
    "fallback",
]


class RouteResult(BaseModel):
    """意图识别结果"""

    intent: Intent = Field(description="本轮消息应该进入的工作流")
    reason: str = Field(description="判断该意图的理由")


class ChargerAgentState(MessagesState):
    """充电桩智能助手主 Graph 状态"""

    previous_workflow: str
    active_workflow: str
    last_additional_info: list[dict]
    draft_ticket: dict | None
    chitchat_count: int
