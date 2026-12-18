"""RAG 知识库构建脚本：将充电桩型号资料与通用文档写入向量库和父块表"""

import asyncio

from langchain_milvus import BM25BuiltInFunction, Milvus

from app.core.config import settings
from app.core.logging import configure_logging, get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.charger_model.service import ChargerModelService
from app.rag.embeddings import create_embeddings
from app.rag.pipeline import KNOWLEDGE_DIR, RAGPipeline

configure_logging(settings.logging.level)
logger = get_logger(__name__)


async def main() -> None:
    embeddings = create_embeddings()
    vector_store = Milvus(
        embedding_function=embeddings,
        collection_name=settings.rag.collection_name,
        builtin_function=BM25BuiltInFunction(analyzer_params={"type": "chinese"}),
        vector_field=["dense", "sparse"],
        connection_args={"uri": settings.rag.milvus_url},
        auto_id=True,
    )
    pipeline = RAGPipeline(vector_store)

    try:
        async with AsyncSessionFactory() as session:
            service = ChargerModelService(session)
            models = await service.list_models()
        logger.info(f"查询到 {len(models)} 个充电桩型号")

        ingested: set[str] = set()
        for model in models:
            if not model.datasheet_name:
                continue
            logger.info(f"正在构建型号知识库: {model.name} -> {model.datasheet_name}")
            await pipeline.ingest_document(model.datasheet_name, model.id)
            ingested.add(model.datasheet_name)

        for file_path in sorted(KNOWLEDGE_DIR.glob("*.md")):
            if file_path.name in ingested:
                continue
            logger.info(f"正在构建通用知识库: {file_path.name}")
            await pipeline.ingest_document(file_path.name, None)

        logger.info("充电桩 RAG 知识库构建完成")
    finally:
        pipeline.close()
        vector_store.client.close()


if __name__ == "__main__":
    asyncio.run(main())
