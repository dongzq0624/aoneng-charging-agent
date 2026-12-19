import re
from typing import Literal

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.logging import get_logger
from .agent_runtime import create_chat_model
from .schemas import RouteResult

logger = get_logger(__name__)

SYSTEM_PROMPT = """
你是充电桩智能服务助手的意图识别节点，请判断用户消息应该交给哪个工作流。

intent只能从以下选项中选择：
- product_select：充电桩产品咨询、型号参数、选型推荐、安装条件、价格咨询
- station_service：找充电站或充电桩、空闲状态、位置导航、电价、充电费用估算、充电操作咨询
- fault_repair：充电故障、故障码、无法启动、充电中断、设备报修、工单进度查询
- human_handoff：投诉、明确要求人工服务或无法处理的高风险问题
- chitchat：与充电桩和充电服务无关的普通聊天
- fallback：无法判断用户意图
""".strip()

SAFETY_PATTERNS = (
    r"起火",
    r"着火",
    r"冒烟",
    r"爆炸",
    r"触电",
    r"烧焦",
    r"焦味",
    r"糊味",
    r"明火",
    r"冒火",
    r"设备漏电",
    r"桩体漏电",
    r"枪线漏电",
    r"人员受伤",
)

SAFETY_RESPONSE = (
    "请立即停止充电并远离设备，不要触碰充电枪和桩体。"
    "如出现冒烟、起火、漏电或人员受伤，请先确保人身安全，必要时拨打 119，并联系站点运维人员处理。"
    "如需人工协助，请拨打售后专线 400 880 9072。"
)

# 转人工时展示的公司联系方式
COMPANY_CONTACT_TEXT = (
    "如需人工协助，请联系奥能电源：\n\n"
    "- **总机**：0571-8896 6622 / 0571-8797 6327\n"
    "- **商务部**：18969902256\n"
    "- **海外事业部**：0571-8738 3609\n"
    "- **售后专线**：400 880 9072\n"
    "- **邮箱**：market@on-eps.com\n"
    "- **网址**：www.aonenhgz.com\n"
    "- **总部**：杭州市拱墅区侯圣街99号4幢15楼\n"
    "- **制造基地**：杭州市余杭区仁和街道奉欣路96号"
)

HUMAN_HANDOFF_PATTERNS = (
    r"转人工",
    r"人工客服",
    r"人工服务",
    r"找人工",
    r"联系人工",
    r"真人客服",
)


def is_human_handoff_query(query: str) -> bool:
    return any(re.search(pattern, query) for pattern in HUMAN_HANDOFF_PATTERNS)


class IntentRouter:

    def __init__(self):
        model = create_chat_model()
        self.route_model = model.with_structured_output(RouteResult).with_config(
            {"tags": ["nostream"]}
        )

    def is_safety_query(self, query: str) -> bool:
        return any(re.search(pattern, query) for pattern in SAFETY_PATTERNS)

    def route(self, query: str, context: str) -> RouteResult | str:
        try:
            # 1.安全紧急问题优先拦截
            if self.is_safety_query(query):
                return SAFETY_RESPONSE

            # 2.寒暄识别
            intent = match_social_intent(query)
            if intent:
                return response_by_social_intent(intent)

            # 3.明确要求人工客服
            if is_human_handoff_query(query):
                return RouteResult(intent="human_handoff", reason="用户明确要求人工客服")

            # 4.基于模型识别意图
            result: RouteResult = self.route_model.invoke(
                [
                    SystemMessage(content=SYSTEM_PROMPT),
                    HumanMessage(
                        content=f"用户问题:{query}\n 历史上下文：{context}\n"
                    ),
                ]
            )
        except Exception as exc:
            logger.warning(f"意图识别失败: {exc}")
            result = RouteResult(intent="fallback", reason="意图识别出现异常")

        logger.info(f"意图识别完成，intent:{result.intent}, reason:{result.reason}")
        return result


SocialIntent = Literal["greeting", "thanks", "goodbye"]

SOCIAL_PATTERNS = {
    "greeting": (
        r"(你|您)?好(呀|啊|哦)?",
        r"嗨",
        r"哈喽",
        r"hello",
        r"hi",
        r"在吗",
    ),
    "thanks": (
        r"谢谢(你|您)?",
        r"多谢(你|您)?",
        r"感谢(你|您)?",
        r"辛苦了",
    ),
    "goodbye": (
        r"再见",
        r"拜拜",
        r"先这样",
        r"没事了",
    ),
}

SOCIAL_RESPONSES = {
    "greeting": "您好，我是奥能电源智能助手，可以帮您选充电桩、找充电站、查电价或提交故障报修。",
    "thanks": "不客气，后续有充电桩选型、充电或报修问题可以随时问我。",
    "goodbye": "好的，后续需要充电服务或报修帮助时随时联系我。",
}


def normalize_message(message: str) -> str:
    return re.sub(r"[\s，。！？、,.!?~～]", "", message).lower()


def match_social_intent(message: str) -> SocialIntent | None:
    normalized = normalize_message(message)
    for intent, patterns in SOCIAL_PATTERNS.items():
        if any(re.fullmatch(pattern, normalized) for pattern in patterns):
            return intent
    return None


def response_by_social_intent(intent: SocialIntent) -> str:
    return SOCIAL_RESPONSES.get(intent, "")


router = IntentRouter()
