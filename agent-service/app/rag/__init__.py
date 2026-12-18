from langchain_milvus import BM25BuiltInFunction, Milvus

from app.core.config import settings
from app.rag.embeddings import create_embeddings
from app.rag.pipeline import RAGPipeline
from app.rag.retriever import ParentChunkRetriever

# 1.初始化向量模型
embeddings = create_embeddings()

# 2.初始化 VectorStore，会自动创建 Collection
vector_store = Milvus(
    embedding_function=embeddings,
    collection_name=settings.rag.collection_name,
    builtin_function=BM25BuiltInFunction(analyzer_params={"type": "chinese"}),
    vector_field=["dense", "sparse"],
    connection_args={"uri": settings.rag.milvus_url},
    auto_id=True,
)

# 3.创建 Pipeline
rag_pipeline = RAGPipeline(vector_store)

# 4.创建 Retriever
retriever = ParentChunkRetriever(vector_store)


# 5.关闭资源
def close_rag():
    rag_pipeline.close()
    vector_store.client.close()


__all__ = ["rag_pipeline", "retriever", "close_rag"]
