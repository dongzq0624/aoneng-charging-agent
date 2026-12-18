from langchain_core.messages import AIMessage, BaseMessage
from langgraph.constants import END, START
from langgraph.graph import StateGraph
from langgraph.types import Command

from .charger_advisor import init_charger_advisor
from .chitchat import init_chitchat_node
from .fault_repair import init_fault_repair, ticket_confirm_node
from .intent_router import router
from .schemas import ChargerAgentState, Intent
from .station_service import init_station_service


# 1. 意图识别节点
def route_node(state: ChargerAgentState) -> Command[Intent]:
    previous_workflow = state.get("active_workflow") or ""
    messages = state["messages"]
    previous_ai_message = find_previous_ai_message(messages)
    context = f"上一轮工作流：{previous_workflow} \n 上一轮AI回复的信息：{previous_ai_message}"

    result = router.route(messages[-1].text, context)

    if isinstance(result, str):
        workflow = (
            "human_handoff"
            if router.is_safety_query(messages[-1].text)
            else "chitchat"
        )
        return Command(
            update={
                "active_workflow": workflow,
                "previous_workflow": previous_workflow,
                "messages": [AIMessage(content=result)],
                "last_additional_info": [],
                "draft_ticket": None,
                "chitchat_count": 0,
            },
            goto=END,
        )

    return Command(
        update={
            "active_workflow": result.intent,
            "previous_workflow": previous_workflow,
            "last_additional_info": [],
            "draft_ticket": None,
        },
        goto=result.intent,
    )


def find_previous_ai_message(messages: list[BaseMessage]) -> str:
    """查找本轮用户消息之前最近一条可展示的AI回复"""
    for message in reversed(messages[:-1]):
        if not isinstance(message, AIMessage):
            continue
        if getattr(message, "tool_calls", None):
            continue
        if message.text:
            return message.text
    return ""


# 2. 人工与兜底节点
def human_handoff_node(state: ChargerAgentState):
    return {
        "messages": [
            AIMessage(
                content=(
                    "已为您转接人工客服，请稍候。"
                    "如涉及设备冒烟、起火、漏电等紧急情况，请立即远离设备并拨打 119。"
                )
            )
        ],
        "last_additional_info": [],
        "draft_ticket": None,
    }


def fallback_node(state: ChargerAgentState):
    return {
        "messages": [
            AIMessage(
                content=(
                    "抱歉，我没能理解您的意思。"
                    "您可以咨询充电桩选型、查找充电站、查询电价或提交故障报修。"
                )
            )
        ],
        "last_additional_info": [],
        "draft_ticket": None,
    }


def after_fault_repair(state: ChargerAgentState) -> str:
    return "ticket_confirm" if state.get("draft_ticket") else END


async def init_charger_agent(checkpointer):
    builder = StateGraph(ChargerAgentState)

    builder.add_node("route", route_node)
    builder.add_node("product_select", init_charger_advisor())
    builder.add_node("station_service", init_station_service())
    builder.add_node("fault_repair", init_fault_repair())
    builder.add_node("ticket_confirm", ticket_confirm_node)
    builder.add_node("chitchat", init_chitchat_node())
    builder.add_node("human_handoff", human_handoff_node)
    builder.add_node("fallback", fallback_node)

    builder.add_edge(START, "route")
    builder.add_edge("product_select", END)
    builder.add_edge("station_service", END)
    builder.add_conditional_edges(
        "fault_repair",
        after_fault_repair,
        {"ticket_confirm": "ticket_confirm", END: END},
    )
    builder.add_edge("ticket_confirm", END)
    builder.add_edge("chitchat", END)
    builder.add_edge("human_handoff", END)
    builder.add_edge("fallback", END)

    return builder.compile(checkpointer=checkpointer)
