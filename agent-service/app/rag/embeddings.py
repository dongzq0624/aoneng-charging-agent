from langchain_core.embeddings import Embeddings
from langchain_ollama import OllamaEmbeddings

from app.core.config import settings


class FastEmbedLocalEmbeddings(Embeddings):
    """基于 fastembed 的本地向量模型封装"""

    def __init__(self, model_name: str):
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name=model_name)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [
            [float(value) for value in vector]
            for vector in self._model.embed(texts)
        ]

    def embed_query(self, text: str) -> list[float]:
        vector = next(iter(self._model.query_embed(text)))
        return [float(value) for value in vector]


def create_embeddings():
    """创建向量模型，支持 Ollama 与 FastEmbed 本地推理"""
    provider = settings.rag.embedding_provider.lower()
    if provider == "fastembed":
        return FastEmbedLocalEmbeddings(model_name=settings.rag.embedding_model)
    return OllamaEmbeddings(
        model=settings.rag.embedding_model,
        dimensions=settings.rag.embedding_dimensions,
    )
