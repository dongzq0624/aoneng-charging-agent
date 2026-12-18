import json

from langchain.chat_models import init_chat_model
from langchain_core.messages import BaseMessage, SystemMessage, ToolMessage

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


def create_chat_model():
    """创建统一的对话模型实例"""
    return init_chat_model(
        model=settings.llm.chat_model,
        api_key=settings.llm.api_key,
        extra_body={"thinking": {"type": "disabled"}},
    )


def message_text(message: BaseMessage) -> str:
    """提取消息文本内容"""
    text = getattr(message, "text", None)
    if isinstance(text, str) and text:
        return text
    content = message.content
    if isinstance(content, str):
        return content
    return json.dumps(content, ensure_ascii=False)


async def run_tool_loop(
    model,
    system_prompt: str,
    messages: list[BaseMessage],
    tools: list,
    tool_registry: dict,
    extract_cards,
    special_tool_handler=None,
    max_steps: int = 5,
) -> tuple[str, list[dict], dict | None]:
    """执行模型与工具的多轮调用，返回最终文本、卡片信息和特殊工具结果"""
    bound_model = model.bind_tools(tools)
    history: list[BaseMessage] = [SystemMessage(content=system_prompt), *messages[-20:]]
    cards: list[dict] = []
    special_result: dict | None = None
    final_text = ""

    for _ in range(max_steps):
        response = await bound_model.ainvoke(history)
        tool_calls = getattr(response, "tool_calls", None) or []
        if not tool_calls:
            final_text = message_text(response)
            return final_text, cards, special_result

        history.append(response)
        for call in tool_calls:
            name = call.get("name", "")
            args = call.get("args", {}) or {}
            tool = tool_registry.get(name)
            if tool is None:
                raw = json.dumps({"error": f"未知工具: {name}"}, ensure_ascii=False)
            else:
                try:
                    result = await tool.ainvoke(args)
                    raw = result if isinstance(result, str) else json.dumps(
                        result, ensure_ascii=False, default=str
                    )
                except Exception as exc:  # 工具异常交给模型解释，不中断对话
                    logger.warning(f"工具 {name} 调用失败: {exc}")
                    raw = json.dumps({"error": f"工具调用失败: {exc}"}, ensure_ascii=False)

            for card in extract_cards(name, raw):
                if card not in cards:
                    cards.append(card)
            if special_tool_handler is not None:
                special = special_tool_handler(name, args, raw)
                if special is not None:
                    special_result = special
            history.append(
                ToolMessage(
                    content=raw,
                    tool_call_id=call.get("id") or name,
                    name=name,
                )
            )

    final_text = "抱歉，处理您的问题需要更多信息，请补充您的需求后再试。"
    return final_text, cards, special_result
