from langchain_core.messages import AIMessage

from app.core.logging import get_logger
from .agent_runtime import create_chat_model, run_tool_loop
from .schemas import ChargerAgentState
from .tools import (
    TOOL_REGISTRY,
    estimate_charging_cost,
    extract_cards,
    get_station_detail,
    get_tariff,
    search_stations,
)

logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是“奥能电源”的找桩与计费助手，负责帮助车主查找充电站、查看充电桩状态、查询分时电价和估算充电费用。
用户未说明城市时，先询问所在城市；当前演示数据城市为杭州，如果用户未指定城市可先说明演示站点位于杭州并询问是否需要查看。
查询站点必须调用 search_stations 或 get_station_detail，查询电价调用 get_tariff，估算费用调用 estimate_charging_cost。
不要编造站点、空闲桩数量、电价或费用，所有数字以工具返回结果为准。
估算费用时要展示计算过程（电费单价 + 服务费单价，乘以充电电量）。
回答中可提醒用户实际费用以订单结算为准，并可引导用户继续咨询或报修。
""".strip()

TOOLS = [
    search_stations,
    get_station_detail,
    get_tariff,
    estimate_charging_cost,
]


class StationServiceNode:

    def __init__(self):
        self.model = create_chat_model()

    async def __call__(self, state: ChargerAgentState) -> dict:
        answer, cards, _ = await run_tool_loop(
            model=self.model,
            system_prompt=SYSTEM_PROMPT,
            messages=list(state["messages"]),
            tools=TOOLS,
            tool_registry=TOOL_REGISTRY,
            extract_cards=extract_cards,
        )
        logger.info("找桩与计费助手回复完成")
        return {
            "messages": [AIMessage(content=answer)],
            "active_workflow": "station_service",
            "last_additional_info": cards,
            "draft_ticket": None,
        }


def init_station_service() -> StationServiceNode:
    return StationServiceNode()
