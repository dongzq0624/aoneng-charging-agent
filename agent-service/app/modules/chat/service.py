import json

from fastapi.encoders import jsonable_encoder
from fastapi.sse import ServerSentEvent
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.chat_thread.exceptions import ChatThreadNotFound
from app.modules.chat_thread.repository import ChatThreadRepository
from .schema import ChatRequest


class ChatService:

    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.agent = agent
        self.repository = ChatThreadRepository(session)

    async def chat_stream(self, user_id: int, request: ChatRequest):
        """实现 Agent 流式对话，推送文本、卡片、确认中断和结束事件"""
        chat_thread = await self.repository.required_owner(user_id, request.thread_id)
        if not chat_thread:
            raise ChatThreadNotFound()

        config = {
            "configurable": {
                "thread_id": str(request.thread_id),
                "user_id": user_id,
            }
        }

        if request.decision is not None:
            graph_input = Command(resume=request.decision)
        else:
            graph_input = {"messages": [HumanMessage(request.message or "")]}

        initial_state = await self.agent.aget_state(config)
        initial_values = initial_state.values or {}
        initial_messages = initial_values.get("messages", [])
        yielded_count = len(initial_messages)
        last_info_key = self._info_key(initial_values.get("last_additional_info"))

        async for state in self.agent.astream(
            graph_input,
            config,
            stream_mode="values",
        ):
            messages = state.get("messages", [])
            while yielded_count < len(messages):
                message = messages[yielded_count]
                yielded_count += 1
                if isinstance(message, AIMessage) and message.text:
                    yield ServerSentEvent(data=message.text, event="message")

            info = state.get("last_additional_info") or []
            info_key = self._info_key(info)
            if info_key != last_info_key:
                last_info_key = info_key
                if info:
                    yield ServerSentEvent(
                        data=jsonable_encoder(info),
                        event="additional_info",
                    )

        snapshot = await self.agent.aget_state(config)
        for item in getattr(snapshot, "interrupts", None) or ():
            value = getattr(item, "value", item)
            yield ServerSentEvent(
                data=jsonable_encoder(value),
                event="interrupt",
            )

        yield ServerSentEvent(data="END", event="done")

    @staticmethod
    def _info_key(info) -> str | None:
        if not info:
            return None
        return json.dumps(
            jsonable_encoder(info),
            ensure_ascii=False,
            sort_keys=True,
        )
