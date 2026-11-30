import json, uuid
from pathlib import Path
from docling.document_converter import DocumentConverter
from docling.chunking import HybridChunker
from llama_index.core import VectorStoreIndex, StorageContext
from llama_index.core.schema import TextNode
from llama_index.vector_stores.qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from .llm import EMBED

vector_store = QdrantVectorStore(client=QdrantClient(url="http://localhost:6333"),
                                 collection_name="unterlagen")
CHUNK_DIR = Path("data/chunks"); CHUNK_DIR.mkdir(parents=True, exist_ok=True)
converter, chunker = DocumentConverter(), HybridChunker()

def ingest_pdf(path: Path, filename: str) -> str:
    doc_id = uuid.uuid4().hex[:8]
    dl_doc = converter.convert(str(path)).document
    nodes = []
    for chunk in chunker.chunk(dl_doc=dl_doc):
        pages = sorted({p.page_no for item in chunk.meta.doc_items for p in item.prov})
        nodes.append(TextNode(
            text=chunker.contextualize(chunk=chunk),  # Text inkl. Überschriften
            metadata={"document_id": doc_id, "filename": filename,
                      "pages": pages, "headings": chunk.meta.headings or []}))
    VectorStoreIndex(nodes, embed_model=EMBED,
                     storage_context=StorageContext.from_defaults(vector_store=vector_store))
    (CHUNK_DIR / f"{doc_id}.json").write_text(
        json.dumps([{"text": n.text, **n.metadata} for n in nodes], ensure_ascii=False))
    return doc_id