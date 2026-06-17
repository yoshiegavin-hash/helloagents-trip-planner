"""知识库管理 Admin API 路由

供管理员管理 RAG 知识库:
- 查看统计面板
- 上传文件 (拖拽 .md)
- 列出已入库文档
- 删除文档
- 列出 knowledge 目录下的文件
- 批量导入
- 搜索预览测试
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Form
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import os
import time
from pathlib import Path

from ...hello_agents.memory.rag.pipeline import (
    load_and_chunk_texts,
    index_chunks,
    search_vectors,
)
from ...config import get_settings

router = APIRouter(prefix="/admin/knowledge", tags=["Admin - 知识库管理"])

# ─── 全局配置 ───────────────────────────────────

KNOWLEDGE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "knowledge")


def _ensure_knowledge_dir():
    """确保知识库目录存在"""
    os.makedirs(KNOWLEDGE_DIR, exist_ok=True)


def _get_rag_pipeline():
    """获取 RAG 管道实例"""
    from .rag import get_rag_pipeline as _get_rag
    return _get_rag()


# ─── 统计面板 ───────────────────────────────────

@router.get("/stats", summary="知识库统计面板")
async def admin_stats():
    """获取知识库统计信息"""
    try:
        pipeline = _get_rag_pipeline()
        raw_stats = pipeline["get_stats"]()

        # 统计 knowledge 目录下的文件
        _ensure_knowledge_dir()
        md_files = list(Path(KNOWLEDGE_DIR).glob("**/*.md"))
        file_stats = []
        for f in md_files:
            stat = f.stat()
            file_stats.append({
                "name": str(f.relative_to(Path(KNOWLEDGE_DIR))),
                "size_bytes": stat.st_size,
                "modified_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)),
            })

        # 按分类统计
        category_counts: Dict[str, int] = {}
        for f in md_files:
            # 尝试从路径中推断分类
            parts = f.relative_to(Path(KNOWLEDGE_DIR)).parts
            category = parts[0] if len(parts) > 1 else "root"
            category_counts[category] = category_counts.get(category, 0) + 1

        return {
            "success": True,
            "vector_store": raw_stats,
            "local_files": {
                "total": len(md_files),
                "files": sorted(file_stats, key=lambda x: x["name"]),
                "by_category": category_counts,
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取统计失败: {str(e)}")


# ─── 上传文件 ───────────────────────────────────

@router.post("/upload", summary="上传文件到知识库")
async def upload_knowledge_file(
    file: UploadFile = File(...),
    city: Optional[str] = Form(None),
    category: str = Form("guide"),
):
    """上传单个 Markdown 文件到知识库"""
    _ensure_knowledge_dir()

    if not file.filename or not file.filename.endswith((".md", ".txt")):
        raise HTTPException(status_code=400, detail="仅支持 .md 和 .txt 文件")

    try:
        content = await file.read()
        text = content.decode("utf-8")

        # 保存到知识库目录
        safe_name = file.filename.replace("/", "_").replace("\\", "_")
        save_path = Path(KNOWLEDGE_DIR) / safe_name

        # 如果文件已存在，加时间戳避免覆盖
        if save_path.exists():
            stem = save_path.stem
            save_path = save_path.with_name(f"{stem}_{int(time.time())}{save_path.suffix}")

        save_path.write_text(text, encoding="utf-8")

        # 入库
        pipeline = _get_rag_pipeline()
        chunks = load_and_chunk_texts(
            paths=[str(save_path)],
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
            "message": f"文件已上传并入库: {save_path.name}",
            "file_name": save_path.name,
            "chunks_count": len(chunks),
        }

    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="文件编码错误，请使用 UTF-8 编码的文本文件")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


# ─── 列出知识库目录下的文件 ──────────────────────

@router.get("/files", summary="列出知识库目录文件")
async def list_knowledge_files(
    subdir: Optional[str] = Query(None, description="子目录名"),
):
    """列出 knowledge 目录下的 Markdown 文件"""
    _ensure_knowledge_dir()
    target = Path(KNOWLEDGE_DIR)
    if subdir:
        target = target / subdir
        if not target.exists():
            return {"success": True, "files": [], "message": f"子目录不存在: {subdir}"}

    md_files = list(target.glob("**/*.md"))
    file_list = []
    for f in md_files:
        stat = f.stat()
        file_list.append({
            "name": f.name,
            "path": str(f.relative_to(Path(KNOWLEDGE_DIR))),
            "size_kb": round(stat.st_size / 1024, 1),
            "modified_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(stat.st_mtime)),
        })

    return {
        "success": True,
        "total": len(file_list),
        "files": sorted(file_list, key=lambda x: x["path"]),
    }


# ─── 搜索预览 ───────────────────────────────────

@router.get("/search", summary="搜索预览 (管理员测试)")
async def admin_search(
    q: str = Query(..., description="搜索关键词", example="北京旅游攻略"),
    top_k: int = Query(5, description="返回数量"),
    city: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
):
    """搜索知识库并返回详细结果"""
    try:
        pipeline = _get_rag_pipeline()
        results = search_vectors(
            store=pipeline["store"],
            query=q,
            top_k=top_k,
            rag_namespace=pipeline["namespace"],
        )

        formatted = []
        for r in results:
            meta = r.get("metadata", {})
            formatted.append({
                "content": meta.get("content", ""),
                "score": round(r.get("score", 0.0), 4),
                "source": meta.get("source_path", ""),
                "city": meta.get("city", ""),
                "category": meta.get("category", ""),
            })

        return {
            "success": True,
            "query": q,
            "total": len(formatted),
            "results": formatted,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"搜索失败: {str(e)}")


# ─── 删除文档 ───────────────────────────────────

@router.delete("/document/{doc_id}", summary="删除知识库文档")
async def delete_document(doc_id: str):
    """从向量库中删除指定文档（通过 source_path 匹配）"""
    try:
        pipeline = _get_rag_pipeline()
        store = pipeline["store"]

        # 查找匹配的向量点
        try:
            results = search_vectors(
                store=store,
                query="delete",
                top_k=1000,
                rag_namespace=pipeline["namespace"],
            )
            matched_ids = [
                r["id"] for r in results
                if r.get("metadata", {}).get("source_path", "").endswith(doc_id)
                or r.get("metadata", {}).get("source", "").endswith(doc_id)
                or doc_id in r.get("id", "")
            ]
        except Exception:
            # 如果 search_vectors 需要 embedding，直接尝试用 doc_id 匹配
            matched_ids = [doc_id]

        if not matched_ids:
            return {"success": False, "message": f"未找到匹配文档: {doc_id}", "deleted": 0}

        deleted = store.delete_vectors(matched_ids)
        return {
            "success": True,
            "message": f"已删除 {len(matched_ids)} 个向量",
            "doc_id": doc_id,
            "deleted": len(matched_ids),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"删除失败: {str(e)}")


# ─── 批量导入 ───────────────────────────────────

@router.post("/batch-import", summary="批量导入知识库")
async def batch_import(
    dir_path: str = Form(None, description="子目录名，默认 knowledge 根目录"),
):
    """从 knowledge 目录批量导入 Markdown 文件"""
    _ensure_knowledge_dir()
    target = Path(KNOWLEDGE_DIR)
    if dir_path:
        target = target / dir_path

    if not target.exists():
        raise HTTPException(status_code=400, detail=f"目录不存在: {target}")

    md_files = list(target.glob("**/*.md"))
    if not md_files:
        return {"success": True, "message": "目录中没有 Markdown 文件", "imported": 0}

    try:
        pipeline = _get_rag_pipeline()
        file_paths = [str(f) for f in md_files]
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
            "message": f"已导入 {len(md_files)} 个文件，共 {len(chunks)} 个分块",
            "imported": len(md_files),
            "chunks_count": len(chunks),
            "files": [f.name for f in md_files],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"批量导入失败: {str(e)}")


# ─── 添加文本 ───────────────────────────────────

@router.post("/text", summary="手动添加文本到知识库")
async def add_knowledge_text(
    content: str = Form(...),
    doc_id: Optional[str] = Form(None),
    city: Optional[str] = Form(None),
    category: str = Form("guide"),
):
    """手动输入文本内容到知识库"""
    try:
        pipeline = _get_rag_pipeline()
        _ensure_knowledge_dir()

        doc_id = doc_id or f"manual_{int(time.time() * 1000)}"
        save_path = Path(KNOWLEDGE_DIR) / f"{doc_id}.md"

        metadata = ""
        if city:
            metadata += f"# 城市: {city}\n"
        if category:
            metadata += f"# 分类: {category}\n\n"

        save_path.write_text(metadata + content, encoding="utf-8")

        chunks = load_and_chunk_texts(
            paths=[str(save_path)],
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
            "message": "文本已入库",
            "doc_id": doc_id,
            "chunks_count": len(chunks),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加失败: {str(e)}")
