"""RAG (检索增强生成) 模块"""

from .document import Document, DocumentProcessor
from .pipeline import (
    load_and_chunk_texts,
    index_chunks,
    embed_query,
    search_vectors,
    rank,
    merge_snippets,
    create_rag_pipeline,
)

__all__ = [
    "Document",
    "DocumentProcessor",
    "load_and_chunk_texts",
    "index_chunks",
    "embed_query",
    "search_vectors",
    "rank",
    "merge_snippets",
    "create_rag_pipeline",
]
