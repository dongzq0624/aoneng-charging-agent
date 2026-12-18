from langchain_core.messages import AIMessage, SystemMessage

from app.core.logging import get_logger
from .agent_runtime import create_chat_model, message_text
from .schemas import ChargerAgentState

logger = get_logger(__name__)

SYSTEM_MESSAGE = """
你是《奥能电源》商城的智能充电助手，负责处理与充电桩业务无关的普通聊天。

要求：
1. 回复友好、自然，最多两句话。
2. 不假装有个人经历、情感、实时信息或外部能力。
3. 不回答医疗、法律、投资、政治等高风险专业建议。
4. 每次回复都自然引导用户回到充电桩选型、找桩充电或故障报修业务。
5. 超出能力范围时，如实说明无法提供。
""".strip()

MAX_COUNT = 2


def init_chitchat_node():
    model = create_chat_model()

    async def chitchat_node(state: ChargerAgentState):
        count = state.get("chitchat_count") or 0
        if state.get("previous_workflow") != "chitchat":
            count = 0

        if count >= MAX_COUNT:
            logger.info("闲聊次数超过最大值，直接返回固定结果")
            return {
                "messages": [
                    AIMessage(
                        content="我主要负责充电桩选型、找桩充电和故障报修，请告诉我您想办理或了解的事项。"
                    )
                ],
                "chitchat_count": count,
                "last_additional_info": [],
                "draft_ticket": None,
            }

        response = await model.ainvoke(
            [SystemMessage(content=SYSTEM_MESSAGE)]
            + list(state["messages"])[-10:]
        )
        return {
            "messages": [AIMessage(content=message_text(response))],
            "chitchat_count": count + 1,
            "last_additional_info": [],
            "draft_ticket": None,
        }

    return chitchat_node
