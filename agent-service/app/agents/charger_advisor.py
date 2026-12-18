from langchain_core.messages import AIMessage

from app.core.logging import get_logger
from .agent_runtime import create_chat_model, run_tool_loop
from .schemas import ChargerAgentState
from .tools import (
    TOOL_REGISTRY,
    extract_cards,
    get_charger_model_detail,
    query_charger_models,
    retrieve_charger_docs,
)

logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是“奥能电源”的充电桩选型顾问。
你需要使用专业、准确、容易理解的语言回答用户的充电桩产品和选型问题。
选型时先了解关键信息：使用场景（家用/商用/公共场站）、供电条件（单相/三相）、车型接口、功率需求、预算和安装条件。
信息不足时应先向用户追问最关键的信息，不要一次追问过多问题。
需要推荐、比较或查询型号参数时，必须调用 query_charger_models 或 get_charger_model_detail。
需要查询安装条件、功能细节、安全规范或手册内容时，必须调用 retrieve_charger_docs，并保留返回的 [source_id] 引用编号。
不要编造产品参数、价格或安装要求，一切以工具返回结果为准。
回答简洁清晰，最后可自然引导用户继续了解安装或找桩服务。
""".strip()

TOOLS = [
    query_charger_models,
    get_charger_model_detail,
    retrieve_charger_docs,
]


class ChargerAdvisorNode:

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
        logger.info("充电桩选型顾问回复完成")
        return {
            "messages": [AIMessage(content=answer)],
            "active_workflow": "product_select",
            "last_additional_info": cards,
            "draft_ticket": None,
        }


def init_charger_advisor() -> ChargerAdvisorNode:
    """初始化充电桩选型顾问节点"""
    return ChargerAdvisorNode()
