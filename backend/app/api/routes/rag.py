"""RAG 知识库管理 API 路由"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import time

from ...hello_agents.memory.rag.pipeline import create_rag_pipeline
from ...hello_agents.memory.rag.document import Document, DocumentProcessor

router = APIRouter(prefix="/rag", tags=["RAG 知识库"])

# 全局 RAG 管道实例（延迟初始化）
_rag_pipeline: Dict[str, Any] = {}


def get_rag_pipeline(namespace: str = "travel") -> Dict[str, Any]:
    """获取或创建 RAG 管道"""
    global _rag_pipeline
    if namespace not in _rag_pipeline:
        # 使用本地 embedding 模型（首次加载会自动下载）
        _rag_pipeline[namespace] = create_rag_pipeline(
            qdrant_url=None,  # 使用本地 Qdrant (内存模式)
            qdrant_api_key=None,
            collection_name="trip_planner_knowledge",
            rag_namespace=namespace,
        )
    return _rag_pipeline[namespace]


# ─── 请求/响应模型 ───────────────────────────────

class AddDocumentRequest(BaseModel):
    content: str
    doc_id: Optional[str] = None
    city: Optional[str] = None
    category: str = "guide"


class AddTextRequest(BaseModel):
    text: str
    doc_id: Optional[str] = None
    city: Optional[str] = None
    category: str = "guide"


class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    city: Optional[str] = None
    category: Optional[str] = None


class AskRequest(BaseModel):
    question: str
    top_k: int = 5


class BatchImportRequest(BaseModel):
    dir_path: str
    city: Optional[str] = None
    category: str = "guide"


# ─── API 端点 ────────────────────────────────────

@router.post(
    "/document",
    summary="添加文档到知识库",
    description="将文本内容添加到 RAG 知识库"
)
async def add_document(request: AddDocumentRequest):
    """添加单个文档"""
    try:
        pipeline = get_rag_pipeline()
        doc_id = request.doc_id or f"doc_{int(time.time() * 1000)}"

        chunks = pipeline["add_documents"](
            file_paths=None,  # 使用文本模式
        )

        # 使用临时文件方式添加文本
        knowledge_dir = "./data/knowledge"
        os.makedirs(knowledge_dir, exist_ok=True)
        tmp_path = os.path.join(knowledge_dir, f"{doc_id}.md")

        metadata_str = ""
        if request.city:
            metadata_str += f"# 城市: {request.city}\n"
        if request.category:
            metadata_str += f"# 分类: {request.category}\n\n"

        with open(tmp_path, 'w', encoding='utf-8') as f:
            f.write(metadata_str + request.content)

        from ...hello_agents.memory.rag.pipeline import load_and_chunk_texts, index_chunks
        chunks = load_and_chunk_texts(
            paths=[tmp_path],
            chunk_size=800,
            chunk_overlap=100,
            namespace=pipeline["namespace"],
            source_label="rag"
        )
        index_chunks(
            store=pipeline["store"],
            chunks=chunks,
            rag_namespace=pipeline["namespace"]
        )

        # 清理临时文件
        try:
            os.remove(tmp_path)
        except Exception:
            pass

        return {
            "success": True,
            "message": "文档已添加",
            "doc_id": doc_id,
            "chunks_count": len(chunks)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加文档失败: {str(e)}")


@router.post(
    "/text",
    summary="添加文本到知识库",
    description="将纯文本内容添加到 RAG 知识库"
)
async def add_text(request: AddTextRequest):
    """添加纯文本"""
    return await add_document(AddDocumentRequest(
        content=request.text,
        doc_id=request.doc_id,
        city=request.city,
        category=request.category
    ))


@router.get(
    "/search",
    summary="搜索知识库",
    description="根据查询文本搜索相关知识内容"
)
async def search_knowledge(
    q: str = Query(..., description="搜索查询", example="北京旅游攻略"),
    top_k: int = Query(5, description="返回结果数量"),
    city: Optional[str] = Query(None, description="按城市过滤"),
    category: Optional[str] = Query(None, description="按分类过滤"),
):
    """搜索知识库"""
    try:
        pipeline = get_rag_pipeline()

        # 构建过滤条件
        filters = {"is_rag_data": True}
        if city:
            filters["city"] = city
        if category:
            filters["category"] = category

        from ...hello_agents.memory.rag.pipeline import search_vectors
        results = search_vectors(
            store=pipeline["store"],
            query=q,
            top_k=top_k,
            rag_namespace=pipeline["namespace"],
        )

        # 格式化结果
        formatted = []
        for r in results:
            meta = r.get("metadata", {})
            formatted.append({
                "content": meta.get("content", ""),
                "score": r.get("score", 0.0),
                "source": meta.get("source_path", ""),
                "city": meta.get("city", ""),
                "category": meta.get("category", ""),
            })

        return {
            "success": True,
            "query": q,
            "results": formatted,
            "total": len(formatted)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


@router.post(
    "/ask",
    summary="智能问答",
    description="基于知识库内容回答用户问题"
)
async def ask_knowledge(request: AskRequest):
    """基于知识库内容智能问答"""
    try:
        # 先检索相关内容
        search_result = await search_knowledge(q=request.question, top_k=request.top_k)
        results = search_result.get("results", [])

        if not results:
            return {
                "success": True,
                "question": request.question,
                "answer": "抱歉，知识库中没有找到相关内容。",
                "context_used": []
            }

        # 构建上下文
        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"[资料{i}] {r['content']}")

        context = "\n\n".join(context_parts)

        return {
            "success": True,
            "question": request.question,
            "context_used": [r["content"][:100] + "..." for r in results],
            "note": "以上为检索到的相关知识，可直接用于 LLM prompt 注入"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@router.get(
    "/stats",
    summary="知识库统计",
    description="获取 RAG 知识库的统计信息"
)
async def get_stats():
    """获取知识库统计"""
    try:
        pipeline = get_rag_pipeline()
        stats = pipeline["get_stats"]()

        return {
            "success": True,
            "namespace": pipeline["namespace"],
            "stats": stats
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


@router.post(
    "/load",
    summary="从目录批量加载",
    description="从指定目录批量加载 Markdown 文件到知识库"
)
async def load_from_directory(dir_path: str = Query("./data/knowledge/guides")):
    """从目录批量加载"""
    try:
        pipeline = get_rag_pipeline()

        if not os.path.exists(dir_path):
            raise HTTPException(status_code=400, detail=f"目录不存在: {dir_path}")

        from ...hello_agents.memory.rag.pipeline import load_and_chunk_texts, index_chunks
        from pathlib import Path

        files = list(Path(dir_path).glob("**/*.md"))
        if not files:
            return {
                "success": True,
                "message": "目录中没有 Markdown 文件",
                "files": []
            }

        file_paths = [str(f) for f in files]
        chunks = load_and_chunk_texts(
            paths=file_paths,
            chunk_size=800,
            chunk_overlap=100,
            namespace=pipeline["namespace"],
            source_label="rag"
        )
        index_chunks(
            store=pipeline["store"],
            chunks=chunks,
            rag_namespace=pipeline["namespace"]
        )

        return {
            "success": True,
            "message": f"已加载 {len(file_paths)} 个文件, 共 {len(chunks)} 个分块",
            "files": [f.name for f in files],
            "chunks_count": len(chunks)
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"加载失败: {str(e)}")
