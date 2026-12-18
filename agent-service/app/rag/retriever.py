from langchain_milvus import Milvus
from pymilvus import Function, FunctionType

from app.core.config import settings
from app.infra.database import AsyncSessionFactory
from .repository import ParentChunkRepository


def create_cross_encoder_ranker(query: str):
    return Function(
        name="dashscope_semantic_ranker",
        input_field_names=["text"],
        function_type=FunctionType.RERANK,
        params={
            "reranker": "model",
            "provider": "ali",
            "model_name": "gte-rerank-v2",
            "queries": [query],
            "max_client_batch_size": 5,
        },
    )


class ParentChunkRetriever:

    def __init__(self, vector_store: Milvus):
        self._vector_store = vector_store

    async def retrieve(
        self,
        query: str,
        k: int,
        charger_model_id: int | None = None,
    ):
        kwargs = {
            "k": k,
            "fetch_k": 10,
        }
        if settings.rag.rerank_enabled:
            kwargs["reranker"] = create_cross_encoder_ranker(query)

        if charger_model_id is not None:
            child_chunks = await self._vector_store.asimilarity_search(
                query,
                expr=f"charger_model_id == {charger_model_id}",
                **kwargs,
            )
            parents = await self._load_parents(child_chunks)
            if parents:
                return parents

        child_chunks = await self._vector_store.asimilarity_search(query, **kwargs)
        return await self._load_parents(child_chunks)

    @staticmethod
    async def _load_parents(child_chunks):
        parent_ids = list(
            dict.fromkeys(
                child.metadata.get("parent_id") for child in child_chunks
            )
        )
        if not parent_ids:
            return []

        async with AsyncSessionFactory() as session:
            repo = ParentChunkRepository(session)
            parents = await repo.query_by_ids(parent_ids)

        parent_id_dict = {str(parent.id): parent for parent in parents}
        return [
            parent_id_dict.get(parent_id)
            for parent_id in parent_ids
            if parent_id_dict.get(parent_id) is not None
        ]
