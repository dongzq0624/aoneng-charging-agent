from pathlib import Path
from uuid import uuid4

from langchain.chat_models import init_chat_model
from langchain_core.documents import Document
from langchain_milvus import Milvus
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)
from mineru import MinerU

from app.core.config import APP_ROOT, settings
from app.core.logging import get_logger
from app.infra.database import AsyncSessionFactory
from app.modules.charger_model.models import ChargerModel
from app.rag.models import ParentChunk
from app.rag.repository import ParentChunkRepository

logger = get_logger(__name__)

KNOWLEDGE_DIR = APP_ROOT / "data" / "raw" / "kb"

MARKDOWN_OPTIMIZATION_PROMPT = """
下面这份 Markdown 文档是从充电桩技术手册 PDF 解析得来，由于 PDF 中的表格可能在解析时错乱，请整理为格式正确的 Markdown。
- 标题等级从 1 级标题开始，逐层增加，目录和文档名不计入标题等级。
- 保留所有参数、单位、表格和故障码对应关系，不得修改或编造数值。
- 输出结果只包含 Markdown 正文，不要解释或代码围栏。
""".strip()


class RAGPipeline:

    def __init__(self, vector_store: Milvus) -> None:
        self._vector_store = vector_store
        self._mineru = MinerU(settings.rag.mineru_token)
        self._model = init_chat_model(
            settings.llm.chat_model,
            api_key=settings.llm.api_key,
            extra_body={"thinking": {"type": "disabled"}},
            max_tokens=10000,
        )
        self._markdown_splitter = MarkdownHeaderTextSplitter(
            headers_to_split_on=[
                ("#", "h1"),
                ("##", "h2"),
                ("###", "h3"),
                ("####", "h4"),
            ],
            strip_headers=True,
        )
        self._child_splitter = RecursiveCharacterTextSplitter(
            chunk_size=500,
            chunk_overlap=50,
            separators=["\n\n", "\n", "。", "；", ";", "，", ","],
            keep_separator="end",
        )
        logger.info("RAG Pipeline 初始化完成")

    async def ingest(self, model: ChargerModel) -> None:
        """按充电桩型号入库规格书"""
        if not model.datasheet_name:
            logger.warning(f"型号 {model.name} 未配置资料文件名，跳过")
            return
        await self.ingest_document(model.datasheet_name, model.id)

    async def ingest_document(
        self,
        file_name: str,
        charger_model_id: int | None = None,
    ) -> None:
        file_path = KNOWLEDGE_DIR / file_name
        if not file_path.exists():
            raise FileNotFoundError(f"知识文档不存在: {file_path}")

        markdown = await self._load_markdown(file_path)
        parent_chunks, child_chunks = self._chunk(
            markdown=markdown,
            document_name=file_name,
            charger_model_id=charger_model_id,
        )
        self._save_child_chunks(
            charger_model_id=charger_model_id,
            document_name=file_name,
            child_chunks=child_chunks,
        )
        await self._save_parent_chunks(
            document_name=file_name,
            parent_chunks=parent_chunks,
        )

    async def _load_markdown(self, file_path: Path) -> str:
        if file_path.suffix.lower() == ".md":
            return file_path.read_text(encoding="utf-8")
        result = self._mineru.extract(str(file_path))
        response = await self._model.ainvoke(
            [
                {"role": "system", "content": MARKDOWN_OPTIMIZATION_PROMPT},
                {"role": "user", "content": result.markdown},
            ]
        )
        return response.content

    def _chunk(
        self,
        markdown: str,
        document_name: str,
        charger_model_id: int | None,
    ) -> tuple[list[ParentChunk], list[Document]]:
        sections = self._markdown_splitter.split_text(markdown)
        parent_chunks: list[ParentChunk] = []
        child_chunks: list[Document] = []

        for section in sections:
            section_path = list(section.metadata.values())
            parent = ParentChunk(
                id=uuid4(),
                charger_model_id=charger_model_id,
                document_name=document_name,
                section_path=section_path,
                content=section.page_content,
            )
            parent_chunks.append(parent)

            section.metadata = {
                "charger_model_id": charger_model_id or 0,
                "parent_id": str(parent.id),
                "document_name": document_name,
            }
            children = self._child_splitter.split_documents([section])
            section_header = "\n".join(section_path) + "\n"
            for child in children:
                child.page_content = section_header + child.page_content
            child_chunks.extend(children)

        return parent_chunks, child_chunks

    def _save_child_chunks(
        self,
        charger_model_id: int | None,
        document_name: str,
        child_chunks: list[Document],
    ) -> None:
        if self._vector_store.client.has_collection(
            self._vector_store.collection_name
        ):
            escaped = document_name.replace('"', '\\"')
            self._vector_store.delete(expr=f'document_name == "{escaped}"')
        self._vector_store.add_documents(child_chunks)

    async def _save_parent_chunks(
        self,
        document_name: str,
        parent_chunks: list[ParentChunk],
    ) -> None:
        async with AsyncSessionFactory() as session:
            async with session.begin():
                repository = ParentChunkRepository(session)
                await repository.delete_by_document(document_name)
                repository.add_all(parent_chunks)

    def close(self):
        """关闭mineru连接"""
        self._mineru.close()
