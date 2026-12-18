import json

from langchain_core.messages import AIMessage
from langgraph.types import interrupt

from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.fault_ticket.schemas import FaultTicketCreate, FaultTicketResponse
from app.modules.fault_ticket.service import FaultTicketService
from .agent_runtime import create_chat_model, run_tool_loop
from .schemas import ChargerAgentState
from .tools import (
    TOOL_REGISTRY,
    extract_cards,
    get_ticket_status,
    lookup_fault_code,
    prepare_fault_ticket,
    retrieve_charger_docs,
)

logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是“奥能电源”的故障排查与报修助手。
处理流程：
1. 涉及冒烟、起火、漏电、触电等安全问题时，第一时间提醒用户停止充电、远离设备、拨打 119 或联系运维，不要继续指导用户操作设备。
2. 收集故障信息：故障码、站点名称、充电桩编号、故障现象、联系电话。
3. 有故障码时调用 lookup_fault_code，需要手册说明时调用 retrieve_charger_docs。
4. 先给出简单的自助排查建议；根据故障码严重程度决定是否建议报修。
5. 用户需要报修且已有站点或桩编号、故障现象时，调用 prepare_fault_ticket 生成报修草稿。
   如果返回 ready=false，请根据 missing 字段向用户追问，不要生成工单。
6. 调用 prepare_fault_ticket 后，回复将提交的报修信息并请用户确认，不要声称工单已经创建。
7. 用户询问工单进度时调用 get_ticket_status。
不要编造故障原因、处理结果或工单状态。
""".strip()

TOOLS = [
    lookup_fault_code,
    retrieve_charger_docs,
    prepare_fault_ticket,
    get_ticket_status,
]


class FaultRepairNode:

    def __init__(self):
        self.model = create_chat_model()

    async def __call__(self, state: ChargerAgentState) -> dict:
        draft_holder: dict[str, dict | None] = {"draft": None}

        def handle_special(tool_name: str, args: dict, raw: str):
            if tool_name != "prepare_fault_ticket":
                return None
            try:
                data = json.loads(raw)
            except Exception:
                return None
            if data.get("ready") and isinstance(data.get("ticket"), dict):
                draft_holder["draft"] = data["ticket"]
                return data["ticket"]
            return None

        answer, cards, _ = await run_tool_loop(
            model=self.model,
            system_prompt=SYSTEM_PROMPT,
            messages=list(state["messages"]),
            tools=TOOLS,
            tool_registry=TOOL_REGISTRY,
            extract_cards=extract_cards,
            special_tool_handler=handle_special,
        )
        draft = draft_holder["draft"]
        logger.info(f"故障报修流程回复完成，是否生成草稿: {draft is not None}")
        return {
            "messages": [AIMessage(content=answer)],
            "active_workflow": "fault_repair",
            "last_additional_info": cards,
            "draft_ticket": draft,
        }


def init_fault_repair() -> FaultRepairNode:
    return FaultRepairNode()


async def ticket_confirm_node(state: ChargerAgentState, config) -> dict:
    """报修工单确认节点：用户确认后才真正创建工单"""
    draft = state.get("draft_ticket")
    if not draft:
        return {
            "messages": [AIMessage(content="当前没有待确认的报修信息。")],
            "last_additional_info": [],
            "draft_ticket": None,
        }

    confirm_info = (
        f"请确认是否提交报修工单：站点 {draft.get('station_name') or '未填写'}，"
        f"桩编号 {draft.get('charger_code') or '未填写'}，"
        f"故障码 {draft.get('fault_code') or '无'}，"
        f"故障现象：{draft.get('symptom')}"
    )
    decision = interrupt(
        {
            "type": "ticket_confirm",
            "action": ["approve", "reject"],
            "confirm_info": confirm_info,
            "ticket": draft,
        }
    )

    action = decision.get("action") if isinstance(decision, dict) else decision
    if action == "approve":
        configurable = (config or {}).get("configurable", {})
        user_id = int(configurable.get("user_id", 1))
        payload = FaultTicketCreate(
            station_name=draft.get("station_name"),
            charger_code=draft.get("charger_code"),
            fault_code=draft.get("fault_code"),
            symptom=draft.get("symptom") or "用户报修",
            contact_phone=draft.get("contact_phone"),
            priority=draft.get("priority"),
            model_id=draft.get("model_id"),
        )
        async with AsyncSessionFactory() as session:
            service = FaultTicketService(session)
            ticket = await service.create_ticket(user_id, payload)
            ticket_data = FaultTicketResponse.model_validate(ticket).model_dump(mode="json")
        logger.info(f"用户确认创建报修工单: {ticket.ticket_no}")
        return {
            "messages": [
                AIMessage(
                    content=(
                        f"报修工单已提交成功，工单号：{ticket.ticket_no}。"
                        "我们会尽快安排运维人员处理，您可以随时发送工单号查询进度。"
                    )
                )
            ],
            "last_additional_info": [
                {
                    "type": "tickets",
                    "title": "报修工单",
                    "tickets": [ticket_data],
                }
            ],
            "draft_ticket": None,
        }

    reason = decision.get("reject_reason") if isinstance(decision, dict) else ""
    message = "已取消提交报修工单。"
    if reason:
        message += f"您反馈的原因是：{reason}。如需重新报修请告诉我。"
    return {
        "messages": [AIMessage(content=message)],
        "last_additional_info": [],
        "draft_ticket": None,
    }
