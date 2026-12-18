from fastapi.encoders import jsonable_encoder
from langchain_core.messages import AIMessage, HumanMessage
from langgraph.graph.state import CompiledStateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from .exceptions import ChatThreadNotFound
from .models import ChatThread
from .repository import ChatThreadRepository
from .schemas import ChatHistoryResponse, ChatMessageResponse


class ChatThreadService:

    def __init__(self, session: AsyncSession, agent: CompiledStateGraph):
        self.session = session
        self.repository = ChatThreadRepository(session)
        self.agent = agent

    async def add(self, user_id: int, title: str) -> ChatThread:
        async with self.session.begin():
            chat_thread = ChatThread(user_id=user_id, title=title)
            await self.repository.add(chat_thread)
            return chat_thread

    async def list_by_user(self, user_id: int):
        return await self.repository.list_by_user_id(user_id)

    async def remove(self, user_id: int, id: str):
        async with self.session.begin():
            chat_thread = await self.repository.required_owner(user_id, id)
            if not chat_thread:
                raise ChatThreadNotFound()
            await self.agent.checkpointer.adelete_thread(id)
            await self.repository.delete(chat_thread)

    async def rename(self, user_id: int, id: str, title: str):
        async with self.session.begin():
            chat_thread = await self.repository.required_owner(user_id, id)
            if not chat_thread:
                raise ChatThreadNotFound()
            chat_thread.title = title
            await self.session.flush()
            await self.session.refresh(chat_thread)
            return chat_thread

    async def get_chat_history(self, user_id: int, thread_id: str):
        chat_thread = await self.repository.required_owner(user_id, thread_id)
        if not chat_thread:
            raise ChatThreadNotFound()

        config = {
            "configurable": {
                "thread_id": thread_id,
                "user_id": user_id,
            }
        }
        state_snapshot = await self.agent.aget_state(config)
        values = state_snapshot.values or {}

        latest_info = jsonable_encoder(values.get("last_additional_info") or [])
        messages: list[ChatMessageResponse] = []
        for message in values.get("messages", []):
            if isinstance(message, HumanMessage):
                role = "user"
            elif isinstance(message, AIMessage):
                role = "assistant"
            else:
                continue
            if message.text:
                messages.append(ChatMessageResponse(role=role, content=message.text))

        if latest_info and messages:
            for message in reversed(messages):
                if message.role == "assistant":
                    message.additional_info = latest_info
                    break

        interrupt_payload = None
        for item in getattr(state_snapshot, "interrupts", None) or ():
            value = getattr(item, "value", item)
            interrupt_payload = jsonable_encoder(value)

        return ChatHistoryResponse(
            thread_id=thread_id,
            messages=messages,
            interrupt=interrupt_payload,
            additional_info=latest_info or None,
        )
