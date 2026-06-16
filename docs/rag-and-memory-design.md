# RAG 与记忆机制设计方案

> **项目**: HelloAgents Trip Planner  
> **版本**: v1.0  
> **日期**: 2026-06-16  
> **状态**: 设计阶段

---

## 目录

- [1. 现状分析](#1-现状分析)
- [2. 架构设计](#2-架构设计)
- [3. RAG 机制设计](#3-rag-机制设计)
- [4. 记忆机制设计](#4-记忆机制设计)
- [5. API 设计](#5-api-设计)
- [6. 数据库设计](#6-数据库设计)
- [7. 集成方案](#7-集成方案)
- [8. 实施路线图](#8-实施路线图)
- [9. 风险评估](#9-风险评估)

---

## 1. 现状分析

### 1.1 技术栈概览

| 层级 | 技术 |
|------|------|
| 后端 | FastAPI + Python 3.13 |
| 前端 | Vue 3.5 + TypeScript + Ant Design Vue |
| Agent 框架 | HelloAgents (本地源码注入) |
| 地图服务 | 高德地图 MCP 协议 |
| LLM | OpenAI 兼容接口 (qwen3.6-plus) |
| 图片服务 | Unsplash REST API |

### 1.2 当前架构

```
┌─────────────────────────────────────────────────────┐
│                    前端 (Vue 3)                      │
│  Home.vue (表单) ──▶ Result.vue (展示/编辑/导出)      │
└─────────────────────┬───────────────────────────────┘
                      │ HTTP (Axios)
                      ▼
┌─────────────────────────────────────────────────────┐
│                  后端 (FastAPI)                       │
│                                                       │
│  ┌───────────┐  ┌───────────┐  ┌───────────┐        │
│  │ trip.py   │  │  map.py   │  │  poi.py   │        │
│  │ /api/trip │  │ /api/map  │  │ /api/poi  │        │
│  └─────┬─────┘  └─────┬─────┘  └─────┬─────┘        │
│        │              │              │               │
│        ▼              ▼              ▼               │
│  ┌─────────────────────────────────────────┐         │
│  │          Agent Layer                     │         │
│  │  attraction_agent ──┐                    │         │
│  │  weather_agent  ────┤ parallel           │         │
│  │  hotel_agent    ────┤ (ThreadPool)       │         │
│  │  planner_agent  ────┘ sequential          │         │
│  └─────────────────────────────────────────┘         │
│                      │                                │
│        ┌─────────────┼─────────────┐                 │
│        ▼             ▼             ▼                 │
│  ┌──────────┐ ┌──────────┐ ┌──────────────┐         │
│  │AMap MCP  │ │ MyLLM    │ │ Unsplash REST│         │
│  └──────────┘ └──────────┘ └──────────────┘         │
└─────────────────────────────────────────────────────┘
```

### 1.3 核心问题清单

| # | 问题 | 严重程度 | 影响 |
|---|------|---------|------|
| 1 | 无 RAG 机制 | **高** | Agent 仅依赖 LLM 内部知识和实时搜索，无法引入结构化旅游攻略、用户评价等外部知识 |
| 2 | 无记忆/持久化 | **高** | 每次请求完全独立，无法积累用户偏好、历史行程，不支持多轮对话优化 |
| 3 | 无数据库 | **高** | 行程无法保存到服务端，无"我的行程"功能 |
| 4 | 无用户画像 | 中 | 无法根据用户历史偏好做个性化推荐 |
| 5 | 错误处理薄弱 | 中 | 外部服务调用失败时无重试或降级策略 |
| 6 | 配置硬编码路径 | 中 | `config.py` 硬编码绝对路径，不可移植 |
| 7 | 无测试覆盖 | 低 | 无单元/集成测试 |
| 8 | Agent 无反思验证 | 低 | 行程质量缺乏自动校验（时间冲突、逻辑不合理等） |

### 1.4 RAG 与记忆机制现状

| 机制 | 是否存在 | 当前实现 |
|------|---------|---------|
| RAG | **否** | 无 embedding、向量库、知识库检索 |
| 短期记忆（对话） | **否** | 无多轮对话历史跟踪 |
| 长期记忆（用户画像） | **否** | 无用户偏好存储 |
| 会话记忆 | **部分** | 前端 sessionStorage，关闭浏览器即丢失 |
| 服务端持久化 | **否** | 无任何数据库 |

---

## 2. 架构设计

### 2.1 目标架构

```
┌──────────────────────────────────────────────────────────────┐
│                      前端 (Vue 3)                             │
│  Home.vue ──▶ Result.vue ──▶ UserProfile.vue ──▶ History.vue  │
└──────────────────────┬───────────────────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────────────────┐
│                     后端 (FastAPI)                             │
│                                                               │
│  ┌─────────────────────────────────────────────────────┐     │
│  │              API Routes Layer                        │     │
│  │  /api/trip/*  /api/map/*  /api/poi/*  /api/memory/*  │     │
│  └─────────────────────────┬───────────────────────────┘     │
│                            │                                  │
│  ┌─────────────────────────┼───────────────────────────┐     │
│  │          Agent Layer    │                           │     │
│  │  ┌──────────────────────┼──────────────────────┐    │     │
│  │  │  RAG Retriever ◀─────┼────▶ Memory Service   │    │     │
│  │  │  (知识检索)           │      (记忆读写)        │    │     │
│  │  └──────────┬───────────┴──────────────┬───────┘    │     │
│  │             │                          │            │     │
│  │  ┌──────────▼──────────────────────────▼───────┐    │     │
│  │  │         Multi-Agent Planner                  │    │     │
│  │  │  attraction │ weather │ hotel │ planner      │    │     │
│  │  └──────────────────────────┬───────────────────┘    │     │
│  └─────────────────────────────┼───────────────────────┘     │
│                                │                              │
│        ┌───────────────────────┼───────────────┐             │
│        ▼                       ▼               ▼             │
│  ┌──────────┐  ┌────────────────────┐  ┌──────────┐         │
│  │ 外部服务  │  │   本地服务          │  │ 数据库   │         │
│  │ AMap MCP │  │   ChromaDB (RAG)   │  │ SQLite   │         │
│  │ MyLLM    │  │   Embedding Model  │  │          │         │
│  │ Unsplash │  │   知识库文件        │  │          │         │
│  └──────────┘  └────────────────────┘  └──────────┘         │
└──────────────────────────────────────────────────────────────┘
```

### 2.2 新增模块总览

| 模块 | 文件路径 | 职责 |
|------|---------|------|
| RAG 知识库 | `backend/app/rag/knowledge_base.py` | 文档入库、向量检索 |
| RAG 数据管道 | `backend/app/rag/pipeline.py` | 数据获取、分块、embedding |
| 记忆服务 | `backend/app/memory/memory_service.py` | 用户画像、对话历史、行程记录 |
| 数据模型 | `backend/app/memory/models.py` | SQLAlchemy ORM 模型 |
| 记忆 API | `backend/app/api/routes/memory.py` | /api/memory/* 路由 |
| 数据目录 | `backend/data/` | SQLite DB + ChromaDB + 知识库文件 |

### 2.3 新增依赖

```
chromadb>=0.5.0          # 向量数据库
sentence-transformers>=3.0  # 本地 Embedding 模型
sqlalchemy>=2.0          # ORM
aiosqlite>=0.20          # SQLite 异步驱动
```

---

## 3. RAG 机制设计

### 3.1 RAG 架构图

```
┌────────────────────────────────────────────────────┐
│                   RAG Pipeline                      │
│                                                      │
│  离线阶段 (构建知识库)                                │
│  ┌──────────────┐    ┌──────────────┐               │
│  │  知识数据源   │    │  数据获取层   │               │
│  │ ┌──────────┐ │    │ ┌──────────┐ │               │
│  │ │旅游攻略   │ │    │ │爬虫/API  │ │               │
│  │ │景点百科   │ │    │ │手动录入  │ │               │
│  │ │美食推荐   │ │    │ │文件导入  │ │               │
│  │ │城市指南   │ │    │ └────┬─────┘ │               │
│  │ │交通信息   │ │    └──────┼──────┘               │
│  │ │用户评价   │ │           │                       │
│  │ └──────────┘ │    ┌──────▼──────┐                │
│  └──────────────┘    │ 文档处理层   │                │
│                      │ - 清洗/格式化│                │
│                      │ - 分块(512)  │                │
│                      │ - 元数据标注  │                │
│                      └──────┬───────┘                │
│                             ▼                        │
│                      ┌──────────────┐                │
│                      │  Embedding层  │                │
│                      │  BGE-m3/     │                │
│                      │  OpenAI text  │                │
│                      └──────┬───────┘                │
│                             ▼                        │
│                      ┌──────────────┐                │
│                      │  向量数据库   │                │
│                      │  ChromaDB    │                │
│                      └──────────────┘                │
│                                                      │
│  在线阶段 (Agent 查询)                                │
│  ┌──────────────┐    ┌──────────────┐               │
│  │  Agent 查询   │───▶│  相似度检索   │               │
│  │ "北京3日游"   │    │  Top-K=5     │               │
│  └──────────────┘    └──────┬───────┘               │
│                             ▼                        │
│                      ┌──────────────┐                │
│                      │  Prompt 注入  │                │
│                      │  "参考以下    │                │
│                      │   旅游攻略..." │               │
│                      └──────┬───────┘                │
│                             ▼                        │
│                      ┌──────────────┐                │
│                      │  LLM 生成行程  │                │
│                      └──────────────┘                │
└────────────────────────────────────────────────────┘
```

### 3.2 知识库数据来源

| 数据源 | 内容 | 格式 | 获取方式 |
|--------|------|------|---------|
| 旅游攻略 | 城市 N 日游经典路线 | Markdown | 手动录入 / 爬取 |
| 景点百科 | 景点介绍、开放时间、门票 | Markdown/JSON | 维基百科 API |
| 美食推荐 | 城市特色餐厅、小吃 | Markdown | 手动录入 |
| 城市交通 | 地铁线路、机场/火车站交通 | Markdown | 手动录入 |
| 季节指南 | 最佳旅行季节、天气特点 | Markdown | 手动录入 |
| 用户行程 | 历史成功行程（脱敏） | JSON | 系统自动采集 |

### 3.3 文档分块策略

```
文档分块规则:
├── 按标题层级分割 (H1/H2 为边界)
├── 每块最大 512 tokens
├── 块间重叠 50 tokens (保持上下文连贯)
└── 每块附加元数据:
    ├── city: 城市名称
    ├── category: 分类 (attraction/food/transport/guide)
    ├── source: 数据来源
    └── updated_at: 更新时间
```

### 3.4 Embedding 方案

| 方案 | 模型 | 维度 | 优点 | 缺点 |
|------|------|------|------|------|
| 本地方案 (推荐) | BGE-m3 | 1024 | 免费、离线、中文优秀 | 需要下载模型 (~2GB) |
| 云端方案 | OpenAI text-embedding-3-small | 1536 | 质量好、免下载 | 有调用成本 |
| 轻量方案 | paraphrase-multilingual-MiniLM | 384 | 模型小 (~240MB) | 中文效果略逊 |

**推荐**: 使用 BGE-m3（中文检索效果最好，且免费离线运行）。

### 3.5 核心代码设计

#### 3.5.1 知识库类 (`backend/app/rag/knowledge_base.py`)

```python
"""旅行知识库管理 — RAG 存储与检索"""

import chromadb
from chromadb.config import Settings
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime

# 默认使用本地 embedding 函数 (BGE-m3)
# 如需使用 OpenAI embedding，切换 EMBEDDING_PROVIDER 配置
try:
    from sentence_transformers import SentenceTransformer
    _default_ef = SentenceTransformer("BAAI/bge-m3")
except ImportError:
    _default_ef = None


class TravelKnowledgeBase:
    """旅行知识库 — 管理文档的入库和检索"""

    def __init__(
        self,
        persist_dir: str = "./data/chroma_db",
        embedding_provider: str = "local",
    ):
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="travel_knowledge",
            metadata={"hnsw:space": "cosine"},
        )
        self.embedding_provider = embedding_provider
        self._ef = _default_ef if embedding_provider == "local" else None

    def _embed(self, texts: List[str]) -> List[List[float]]:
        """将文本转为向量"""
        if self.embedding_provider == "local" and self._ef:
            embeddings = self._ef.encode(texts, show_progress_bar=False)
            return embeddings.tolist()
        # Chroma 内置 default 作为 fallback
        return []  # Chroma 会自动处理

    def add_document(
        self,
        doc_id: str,
        content: str,
        metadata: Dict[str, Any],
    ) -> None:
        """添加单个文档到知识库"""
        self.collection.add(
            documents=[content],
            metadatas=[{**metadata, "created_at": datetime.now().isoformat()}],
            ids=[doc_id],
        )

    def add_documents(
        self,
        documents: List[Dict[str, Any]],
    ) -> int:
        """批量添加文档

        Args:
            documents: [{"id": "...", "content": "...", "metadata": {...}}, ...]

        Returns:
            成功添加的文档数量
        """
        ids = [d["id"] for d in documents]
        contents = [d["content"] for d in documents]
        metadatas = [
            {**d.get("metadata", {}), "created_at": datetime.now().isoformat()}
            for d in documents
        ]
        self.collection.add(documents=contents, metadatas=metadatas, ids=ids)
        return len(ids)

    def query(
        self,
        query_text: str,
        n_results: int = 5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """检索相关文档

        Args:
            query_text: 查询文本
            n_results: 返回结果数量
            filters: Chroma where 过滤条件

        Returns:
            {"documents": [...], "metadatas": [...], "distances": [...]}
        """
        kwargs: Dict[str, Any] = {
            "query_texts": [query_text],
            "n_results": n_results,
        }
        if filters:
            kwargs["where"] = filters
        return self.collection.query(**kwargs)

    def delete_document(self, doc_id: str) -> None:
        """删除文档"""
        self.collection.delete(ids=[doc_id])

    def get_stats(self) -> Dict[str, Any]:
        """获取知识库统计信息"""
        return {
            "total_documents": self.collection.count(),
            "embedding_provider": self.embedding_provider,
        }

    def batch_load(self, data_dir: str) -> int:
        """从本地目录批量加载 Markdown 文件

        Args:
            data_dir: 包含 .md 文件的目录

        Returns:
            加载的文件数量
        """
        count = 0
        for file in Path(data_dir).glob("**/*.md"):
            content = file.read_text(encoding="utf-8")
            self.add_document(
                doc_id=file.stem,
                content=content,
                metadata={"source": str(file), "type": "guide"},
            )
            count += 1
        return count
```

#### 3.5.2 文档处理管道 (`backend/app/rag/pipeline.py`)

```python
"""RAG 数据处理管道 — 获取、分块、入库"""

import re
from typing import List, Dict, Any
from pathlib import Path
from .knowledge_base import TravelKnowledgeBase


class DocumentChunker:
    """文档分块器"""

    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_by_markdown(self, text: str) -> List[str]:
        """按 Markdown 标题层级分块"""
        # 按 H2 标题分割
        sections = re.split(r"\n## ", text)
        chunks = []
        for section in sections:
            # 如果 section 仍然太大，按段落分割
            if len(section) > self.chunk_size:
                paragraphs = section.split("\n\n")
                current_chunk = ""
                for para in paragraphs:
                    if len(current_chunk) + len(para) > self.chunk_size:
                        if current_chunk:
                            chunks.append(current_chunk.strip())
                        current_chunk = para
                    else:
                        current_chunk += "\n\n" + para if current_chunk else para
                if current_chunk:
                    chunks.append(current_chunk.strip())
            else:
                chunks.append(section.strip())
        return chunks


class RAGPipeline:
    """RAG 数据处理管道"""

    def __init__(self, kb: TravelKnowledgeBase):
        self.kb = kb
        self.chunker = DocumentChunker()

    def load_markdown_file(
        self,
        file_path: str,
        city: str,
        category: str = "guide",
    ) -> int:
        """加载单个 Markdown 文件到知识库

        Args:
            file_path: 文件路径
            city: 城市名称 (元数据)
            category: 分类 (attraction/food/transport/guide)

        Returns:
            入库的 chunk 数量
        """
        content = Path(file_path).read_text(encoding="utf-8")
        chunks = self.chunker.chunk_by_markdown(content)

        documents = []
        file_stem = Path(file_path).stem
        for i, chunk in enumerate(chunks):
            doc_id = f"{file_stem}_chunk_{i}"
            documents.append(
                {
                    "id": doc_id,
                    "content": chunk,
                    "metadata": {
                        "source": str(file_path),
                        "city": city,
                        "category": category,
                        "chunk_index": i,
                    },
                }
            )

        return self.kb.add_documents(documents)

    def ingest_travel_data(
        self,
        data: List[Dict[str, Any]],
    ) -> int:
        """批量导入旅行数据

        Args:
            data: [{"title": "...", "content": "...", "city": "...", "category": "..."}, ...]

        Returns:
            入库数量
        """
        documents = []
        for item in data:
            chunks = self.chunker.chunk_by_markdown(item["content"])
            for i, chunk in enumerate(chunks):
                documents.append(
                    {
                        "id": f"{item['title']}_chunk_{i}",
                        "content": chunk,
                        "metadata": {
                            "city": item.get("city", "unknown"),
                            "category": item.get("category", "guide"),
                            "source": item.get("source", "manual"),
                            "chunk_index": i,
                        },
                    }
                )

        return self.kb.add_documents(documents)
```

#### 3.5.3 集成到 Agent 流程

在 `trip_planner_agent.py` 中，Planner Agent 调用前注入 RAG 检索结果：

```python
# 在 generate_trip() 方法中
from ..rag.knowledge_base import TravelKnowledgeBase

# ...

# RAG 检索相关知识
kb = TravelKnowledgeBase()
rag_results = kb.query(
    query_text=f"{city} {days}天旅游攻略",
    n_results=3,
    filters={"city": city},  # 可按城市过滤
)

# 构建 RAG 上下文
rag_context_parts = []
if rag_results and rag_results.get("documents"):
    for doc in rag_results["documents"][0]:
        rag_context_parts.append(doc)

rag_context = "\n---\n".join(rag_context_parts) if rag_context_parts else "无额外参考知识"

# 注入到 Planner 的 prompt
planner_prompt = f"""
你是一个专业的旅行行程规划师。请根据以下信息生成JSON格式的行程计划。

【用户请求】
城市: {city}
天数: {days}
预算: {budget}
偏好: {preferences}

【参考知识】(来自旅游攻略知识库)
{rag_context}

【实时数据】
景点列表: {attractions}
天气信息: {weather}
酒店列表: {hotels}

请综合以上信息，生成合理的行程计划。
"""
```

---

## 4. 记忆机制设计

### 4.1 记忆分层

```
┌─────────────────────────────────────────────────┐
│                  Memory System                    │
│                                                    │
│  ┌───────────────────────────────────────────┐   │
│  │  短期记忆 (Short-term / Conversation)      │   │
│  │                                            │   │
│  │  - 当前会话的多轮对话历史                   │   │
│  │  - 用户实时反馈:                           │   │
│  │    "我不想去这个景点"                       │   │
│  │    "换个便宜点的酒店"                       │   │
│  │  - 存储: SQLite conversation_history 表    │   │
│  │  - TTL: 会话结束后保留 30 天               │   │
│  └───────────────────────────────────────────┘   │
│                                                    │
│  ┌───────────────────────────────────────────┐   │
│  │  长期记忆 (Long-term / User Profile)       │   │
│  │                                            │   │
│  │  - 用户偏好 (从历史行程中自动提取 + 手动设置) │   │
│  │    * 旅行节奏: 紧凑 / 休闲                  │   │
│  │    * 偏好类型: 自然风光 / 历史古迹 / 美食   │   │
│  │    * 预算档位: 经济 / 舒适 / 豪华           │   │
│  │  - 去过的城市列表                          │   │
│  │  - 收藏的景点/餐厅                         │   │
│  │  - 存储: SQLite user_profiles 表           │   │
│  │  - TTL: 永久                               │   │
│  └───────────────────────────────────────────┘   │
│                                                    │
│  ┌───────────────────────────────────────────┐   │
│  │  历史记忆 (Episodic / Trip Records)        │   │
│  │                                            │   │
│  │  - 过往所有行程记录                         │   │
│  │  - 每次行程的用户反馈                       │   │
│  │  - 用于: 避免重复推荐、相似行程参考         │   │
│  │  - 存储: SQLite trip_records 表            │   │
│  │  - TTL: 永久                               │   │
│  └───────────────────────────────────────────┘   │
└─────────────────────────────────────────────────┘
```

### 4.2 核心代码设计

#### 4.2.1 数据库模型 (`backend/app/memory/models.py`)

```python
"""记忆系统数据库模型"""

from sqlalchemy import Column, Integer, String, Text, JSON, DateTime, Float
from sqlalchemy.orm import DeclarativeBase
from datetime import datetime, timezone


class Base(DeclarativeBase):
    pass


class UserProfile(Base):
    """用户画像表"""

    __tablename__ = "user_profiles"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), unique=True, nullable=False, index=True)
    nickname = Column(String(64))
    preferences = Column(JSON, default=dict)
    # preferences 结构:
    # {
    #   "pace": "relaxed",           # 旅行节奏: relaxed / normal / fast
    #   "budget_level": "comfort",   # 预算档位: budget / comfort / luxury
    #   "interests": ["history", "food"],  # 兴趣标签
    #   "avoid_types": ["shopping"], # 不喜欢的类型
    #   "food_preference": "local",  # 餐饮偏好: local / chain / fine_dining
    #   "transport_preference": "public",  # 交通偏好: public / taxi / walk
    # }
    visited_cities = Column(JSON, default=list)  # ["北京", "上海", ...]
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )


class TripRecord(Base):
    """行程记录表"""

    __tablename__ = "trip_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False, index=True)
    session_id = Column(String(64), index=True)
    city = Column(String(64), nullable=False)
    days = Column(Integer, nullable=False)
    budget = Column(Float)
    plan_data = Column(JSON)  # 完整行程 JSON
    user_feedback = Column(JSON)  # 用户反馈 {"rating": 4, "comments": "..."}
    is_favorite = Column(Integer, default=0)  # 0=否, 1=是
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class ConversationHistory(Base):
    """对话历史表"""

    __tablename__ = "conversation_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), nullable=False, index=True)
    user_id = Column(String(64), index=True)
    role = Column(String(16), nullable=False)  # "user" / "assistant" / "system"
    content = Column(Text, nullable=False)
    metadata = Column(JSON, default=dict)  # {"type": "feedback", "action": "regenerate"}
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))


class UserFavorite(Base):
    """用户收藏表"""

    __tablename__ = "user_favorites"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False, index=True)
    item_type = Column(String(32), nullable=False)  # "attraction" / "restaurant" / "hotel" / "trip"
    item_id = Column(String(64), nullable=False)
    item_data = Column(JSON)  # 快照数据
    notes = Column(Text)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
```

#### 4.2.2 记忆服务 (`backend/app/memory/memory_service.py`)

```python
"""记忆服务 — 统一管理用户记忆的读写"""

from typing import Optional, List, Dict, Any
from sqlalchemy import create_engine, desc
from sqlalchemy.orm import sessionmaker, Session
from .models import Base, UserProfile, TripRecord, ConversationHistory, UserFavorite
from datetime import datetime, timezone


class MemoryService:
    """用户记忆管理服务"""

    def __init__(self, db_url: str = "sqlite:///./data/trip_memory.db"):
        self.engine = create_engine(db_url, echo=False)
        Base.metadata.create_all(self.engine)
        self.SessionFactory = sessionmaker(bind=self.engine)

    # ─── 用户画像 ───────────────────────────────

    def get_user_profile(self, user_id: str) -> Optional[Dict[str, Any]]:
        """获取用户画像"""
        with self.SessionFactory() as session:
            profile = session.query(UserProfile).filter_by(user_id=user_id).first()
            if not profile:
                return None
            return {
                "user_id": profile.user_id,
                "nickname": profile.nickname,
                "preferences": profile.preferences or {},
                "visited_cities": profile.visited_cities or [],
            }

    def create_user_profile(
        self, user_id: str, nickname: str = None, preferences: dict = None
    ) -> Dict[str, Any]:
        """创建用户画像"""
        with self.SessionFactory() as session:
            profile = UserProfile(
                user_id=user_id,
                nickname=nickname,
                preferences=preferences or {},
            )
            session.add(profile)
            session.commit()
            return self.get_user_profile(user_id)

    def update_preferences(self, user_id: str, preferences: Dict[str, Any]) -> None:
        """更新用户偏好 (合并式更新)"""
        with self.SessionFactory() as session:
            profile = session.query(UserProfile).filter_by(user_id=user_id).first()
            if profile:
                current = profile.preferences or {}
                current.update(preferences)
                profile.preferences = current
            else:
                profile = UserProfile(
                    user_id=user_id, preferences=preferences
                )
                session.add(profile)
            session.commit()

    def mark_city_visited(self, user_id: str, city: str) -> None:
        """标记城市已访问"""
        with self.SessionFactory() as session:
            profile = session.query(UserProfile).filter_by(user_id=user_id).first()
            if profile:
                visited = set(profile.visited_cities or [])
                visited.add(city)
                profile.visited_cities = list(visited)
                session.commit()

    # ─── 行程记录 ───────────────────────────────

    def save_trip(
        self,
        user_id: str,
        session_id: str,
        city: str,
        days: int,
        plan_data: Dict[str, Any],
        budget: float = None,
    ) -> int:
        """保存行程记录"""
        with self.SessionFactory() as session:
            record = TripRecord(
                user_id=user_id,
                session_id=session_id,
                city=city,
                days=days,
                budget=budget,
                plan_data=plan_data,
            )
            session.add(record)
            session.commit()
            return record.id

    def update_trip_feedback(self, trip_id: int, feedback: Dict[str, Any]) -> None:
        """更新行程反馈"""
        with self.SessionFactory() as session:
            record = session.query(TripRecord).filter_by(id=trip_id).first()
            if record:
                record.user_feedback = feedback
                session.commit()

    def toggle_favorite_trip(self, trip_id: int) -> bool:
        """切换行程收藏状态"""
        with self.SessionFactory() as session:
            record = session.query(TripRecord).filter_by(id=trip_id).first()
            if record:
                record.is_favorite = 1 - record.is_favorite
                session.commit()
                return record.is_favorite == 1
            return False

    def get_user_trips(
        self, user_id: str, limit: int = 20, favorites_only: bool = False
    ) -> List[Dict[str, Any]]:
        """获取用户历史行程"""
        with self.SessionFactory() as session:
            query = (
                session.query(TripRecord)
                .filter_by(user_id=user_id)
                .order_by(desc(TripRecord.created_at))
                .limit(limit)
            )
            if favorites_only:
                query = query.filter_by(is_favorite=1)
            records = query.all()
            return [
                {
                    "id": r.id,
                    "city": r.city,
                    "days": r.days,
                    "budget": r.budget,
                    "plan_data": r.plan_data,
                    "feedback": r.user_feedback,
                    "is_favorite": r.is_favorite,
                    "created_at": r.created_at.isoformat(),
                }
                for r in records
            ]

    def get_similar_trips(
        self, city: str, exclude_user_id: str = None, limit: int = 5
    ) -> List[Dict[str, Any]]:
        """获取相似行程 (用于 RAG 参考)"""
        with self.SessionFactory() as session:
            query = (
                session.query(TripRecord)
                .filter_by(city=city, is_favorite=1)
                .order_by(desc(TripRecord.created_at))
                .limit(limit)
            )
            if exclude_user_id:
                query = query.filter(TripRecord.user_id != exclude_user_id)
            records = query.all()
            return [
                {
                    "city": r.city,
                    "days": r.days,
                    "plan_summary": self._extract_plan_summary(r.plan_data),
                }
                for r in records
            ]

    def _extract_plan_summary(self, plan_data: dict) -> str:
        """从行程数据中提取摘要"""
        if not plan_data:
            return ""
        daily_plans = plan_data.get("daily_plans", [])
        summary_parts = []
        for day in daily_plans[:3]:  # 只取前3天
            attractions = day.get("attractions", [])
            names = [a.get("name", "") for a in attractions[:2]]
            summary_parts.append(f"Day {day.get('day', '?')}: {', '.join(names)}")
        return " | ".join(summary_parts)

    # ─── 对话历史 ───────────────────────────────

    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        user_id: str = None,
        metadata: dict = None,
    ) -> None:
        """添加一条对话消息"""
        with self.SessionFactory() as session:
            msg = ConversationHistory(
                session_id=session_id,
                user_id=user_id,
                role=role,
                content=content,
                metadata=metadata or {},
            )
            session.add(msg)
            session.commit()

    def get_conversation(
        self, session_id: str, limit: int = 20
    ) -> List[Dict[str, Any]]:
        """获取对话历史"""
        with self.SessionFactory() as session:
            messages = (
                session.query(ConversationHistory)
                .filter_by(session_id=session_id)
                .order_by(ConversationHistory.created_at)
                .limit(limit)
            ).all()
            return [
                {
                    "role": m.role,
                    "content": m.content,
                    "metadata": m.metadata,
                    "created_at": m.created_at.isoformat(),
                }
                for m in messages
            ]

    def clear_conversation(self, session_id: str) -> int:
        """清空指定会话的对话历史"""
        with self.SessionFactory() as session:
            count = (
                session.query(ConversationHistory)
                .filter_by(session_id=session_id)
                .delete()
            )
            session.commit()
            return count

    # ─── 收藏管理 ───────────────────────────────

    def add_favorite(
        self,
        user_id: str,
        item_type: str,
        item_id: str,
        item_data: dict = None,
        notes: str = None,
    ) -> int:
        """添加收藏"""
        with self.SessionFactory() as session:
            fav = UserFavorite(
                user_id=user_id,
                item_type=item_type,
                item_id=item_id,
                item_data=item_data,
                notes=notes,
            )
            session.add(fav)
            session.commit()
            return fav.id

    def remove_favorite(self, user_id: str, fav_id: int) -> bool:
        """取消收藏"""
        with self.SessionFactory() as session:
            result = (
                session.query(UserFavorite)
                .filter_by(id=fav_id, user_id=user_id)
                .delete()
            )
            session.commit()
            return result > 0

    def get_user_favorites(
        self, user_id: str, item_type: str = None
    ) -> List[Dict[str, Any]]:
        """获取用户收藏列表"""
        with self.SessionFactory() as session:
            query = session.query(UserFavorite).filter_by(user_id=user_id)
            if item_type:
                query = query.filter_by(item_type=item_type)
            favs = query.order_by(desc(UserFavorite.created_at)).all()
            return [
                {
                    "id": f.id,
                    "item_type": f.item_type,
                    "item_id": f.item_id,
                    "item_data": f.item_data,
                    "notes": f.notes,
                    "created_at": f.created_at.isoformat(),
                }
                for f in favs
            ]

    # ─── 偏好自动提取 ──────────────────────────

    def extract_preferences_from_trip(
        self, plan_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """从行程数据中自动推断用户偏好"""
        prefs = {}
        daily_plans = plan_data.get("daily_plans", [])

        # 旅行节奏 (根据每天景点数量)
        if daily_plans:
            avg_attractions = sum(
                len(day.get("attractions", [])) for day in daily_plans
            ) / len(daily_plans)
            if avg_attractions > 4:
                prefs["pace"] = "fast"
            elif avg_attractions < 2:
                prefs["pace"] = "relaxed"
            else:
                prefs["pace"] = "normal"

        # 兴趣类型 (从景点 category 推断)
        categories = {}
        for day in daily_plans:
            for attraction in day.get("attractions", []):
                cat = attraction.get("category", "general")
                categories[cat] = categories.get(cat, 0) + 1

        if categories:
            top_categories = sorted(categories.items(), key=lambda x: -x[1])[:3]
            prefs["interests"] = [cat for cat, _ in top_categories]

        return prefs
```

---

## 5. API 设计

### 5.1 记忆管理 API (`/api/memory/*`)

| Method | Path | 说明 | 请求体 | 响应 |
|--------|------|------|--------|------|
| GET | `/api/memory/profile` | 获取用户画像 | `X-User-Id` header | `UserProfile` |
| POST | `/api/memory/profile` | 创建/更新用户画像 | `UpdateProfileRequest` | `UserProfile` |
| PATCH | `/api/memory/preferences` | 更新偏好 | `PreferencesUpdate` | `{"ok": true}` |
| GET | `/api/memory/trips` | 获取历史行程 | `?limit=20&favorites=false` | `List[TripRecord]` |
| POST | `/api/memory/trips/{id}/feedback` | 提交行程反馈 | `FeedbackRequest` | `{"ok": true}` |
| POST | `/api/memory/trips/{id}/favorite` | 切换收藏 | — | `{"is_favorite": true}` |
| GET | `/api/memory/favorites` | 获取收藏列表 | `?type=attraction` | `List[Favorite]` |
| POST | `/api/memory/favorites` | 添加收藏 | `FavoriteRequest` | `{"id": 1}` |
| DELETE | `/api/memory/favorites/{id}` | 取消收藏 | — | `{"ok": true}` |
| GET | `/api/memory/conversation/{session_id}` | 获取对话历史 | — | `List[Message]` |

### 5.2 RAG 管理 API (`/api/rag/*`)

| Method | Path | 说明 | 请求体 | 响应 |
|--------|------|------|--------|------|
| POST | `/api/rag/documents` | 添加文档 | `AddDocumentRequest` | `{"count": 1}` |
| POST | `/api/rag/documents/batch` | 批量导入 | `BatchImportRequest` | `{"count": N}` |
| GET | `/api/rag/search` | 搜索知识 | `?q=北京美食&n=5` | `SearchResult` |
| DELETE | `/api/rag/documents/{id}` | 删除文档 | — | `{"ok": true}` |
| GET | `/api/rag/stats` | 知识库统计 | — | `KnowledgeStats` |
| POST | `/api/rag/load` | 从目录加载 | `{"dir": "data/guides"}` | `{"count": N}` |

### 5.3 行程规划 API 增强 (`/api/trip/plan`)

在现有接口基础上增加记忆感知能力：

```
POST /api/trip/plan

Headers:
  X-User-Id: user_001
  X-Session-Id: session_abc123

Body:
{
  "city": "北京",
  "days": 3,
  "budget": 3000,
  "preferences": { "pace": "relaxed" }  // 可选, 会与服务端画像合并
}

Response:
{
  "success": true,
  "message": "行程规划成功",
  "data": { ... trip plan ... },
  "trip_id": 42,                        // 新增: 行程ID (用于反馈)
  "context": {                          // 新增: 上下文信息
    "used_memory": true,                // 是否使用了记忆
    "rag_docs_count": 3,               // 引用的知识文档数
    "preferences_source": "profile"     // 偏好来源: profile / request / default
  }
}
```

---

## 6. 数据库设计

### 6.1 数据库选型

| 方案 | 数据库 | 适用场景 | 选择 |
|------|--------|---------|------|
| 初期 (当前) | SQLite | 个人使用、开发测试 | **SQLite** |
| 后期扩展 | PostgreSQL | 多用户、高并发 | 升级路径明确 |

### 6.2 ER 图

```
┌─────────────┐       ┌─────────────────┐       ┌──────────────────────┐
│ user_profiles│      │  trip_records   │       │ conversation_history │
├─────────────┤       ├─────────────────┤       ├──────────────────────┤
│ id (PK)     │◀──┐   │ id (PK)         │   ┌──▶│ id (PK)              │
│ user_id (UQ)│   └───│ user_id (FK)    │   │   │ session_id           │
│ nickname    │       │ session_id      │   │   │ user_id (FK)         │
│ preferences │       │ city            │   │   │ role                 │
│ visited_*   │       │ days            │   │   │ content              │
│ created_at  │       │ budget          │   │   │ metadata             │
│ updated_at  │       │ plan_data       │   │   │ created_at           │
└─────────────┘       │ user_feedback   │   │   └──────────────────────┘
                      │ is_favorite     │   │
                      │ created_at      │   │   ┌──────────────────────┐
                      └────────┬────────┘   │   │   user_favorites     │
                               │            │   ├──────────────────────┤
                      ┌────────▼────────┐   │   │ id (PK)              │
                      │  (ChromaDB)     │   │   │ user_id (FK)         │
                      │  travel_knowledge│   └──│ item_type            │
                      ├─────────────────┤       │ item_id              │
                      │ id              │       │ item_data            │
                      │ document (text) │       │ notes                │
                      │ metadata        │       │ created_at           │
                      │ embedding       │       └──────────────────────┘
                      └─────────────────┘
```

### 6.3 数据目录结构

```
backend/data/
├── trip_memory.db          # SQLite 数据库
├── chroma_db/              # ChromaDB 向量存储
│   └── travel_knowledge/
└── knowledge/              # 原始知识文件
    ├── guides/             # 旅游攻略
    │   ├── beijing_3days.md
    │   ├── shanghai_2days.md
    │   └── ...
    ├── attractions/        # 景点百科
    ├── food/               # 美食推荐
    └── transport/          # 交通指南
```

---

## 7. 集成方案

### 7.1 修改现有文件清单

| 文件 | 修改内容 |
|------|---------|
| `backend/requirements.txt` | 添加 chromadb, sentence-transformers, sqlalchemy, aiosqlite |
| `backend/app/api/main.py` | 注册 memory.py 和 rag.py 路由 |
| `backend/app/api/routes/trip.py` | 集成 MemoryService 和 RAG 检索 |
| `backend/app/agents/trip_planner_agent.py` | 注入 RAG 上下文和记忆数据到 prompt |
| `backend/app/config.py` | 添加数据库路径和 embedding 配置 |

### 7.2 新增文件清单

| 文件 | 说明 |
|------|------|
| `backend/app/rag/__init__.py` | RAG 模块初始化 |
| `backend/app/rag/knowledge_base.py` | 知识库核心类 |
| `backend/app/rag/pipeline.py` | 数据处理管道 |
| `backend/app/memory/__init__.py` | 记忆模块初始化 |
| `backend/app/memory/models.py` | SQLAlchemy 模型 |
| `backend/app/memory/memory_service.py` | 记忆服务 |
| `backend/app/api/routes/memory.py` | 记忆管理 API 路由 |
| `backend/app/api/routes/rag.py` | RAG 管理 API 路由 |
| `backend/data/` | 数据目录 (DB + 向量库 + 知识文件) |
| `backend/data/knowledge/guides/beijing_3days.md` | 示例攻略文件 |

### 7.3 行程规划流程变更

```
原始流程:
  用户请求 ──▶ Agent 并行搜索 ──▶ Planner 合成 ──▶ 返回行程

新流程:
  用户请求
    │
    ├──▶ MemoryService.get_user_profile(user_id)        // 获取偏好
    ├──▶ MemoryService.get_user_trips(user_id)          // 获取历史
    ├──▶ MemoryService.get_conversation(session_id)     // 获取对话
    ├──▶ TravelKnowledgeBase.query(city + days)          // RAG 检索
    │
    ▼
  Agent 并行搜索 (AMap MCP)
    │
    ▼
  Planner 合成 (注入: 偏好 + 历史 + 对话 + RAG 知识 + 实时数据)
    │
    ▼
  MemoryService.save_trip(...)                          // 保存行程
  MemoryService.add_message(...)                        // 记录对话
  MemoryService.extract_preferences(...)                 // 更新画像
    │
    ▼
  返回行程 (含 trip_id、上下文信息)
```

### 7.4 Planner Prompt 模板

```python
PLANNER_PROMPT_TEMPLATE = """
你是一个专业的旅行行程规划师。请根据以下信息生成JSON格式的行程计划。

## 用户请求
- 城市: {city}
- 天数: {days}
- 预算: {budget} 元
- 出行人员: {travelers}

## 用户偏好 (来自记忆系统)
{preferences_text}

## 历史行程 (来自记忆系统, 避免重复推荐)
{history_text}

## 对话历史 (用户反馈)
{conversation_text}

## 参考知识 (来自 RAG 知识库)
{rag_context}

## 实时数据
### 景点推荐
{attractions}

### 天气信息
{weather}

### 酒店推荐
{hotels}

## 输出要求
请输出JSON格式，严格遵循以下schema:
{schema_definition}
"""
```

---

## 8. 实施路线图

### Phase 1: 基础设施 (1-2 天)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 安装新依赖 | `requirements.txt` 更新 | P0 |
| 创建数据库模型 | `memory/models.py` | P0 |
| 创建 MemoryService | `memory/memory_service.py` | P0 |
| 创建 memory API 路由 | `api/routes/memory.py` | P0 |
| 注册路由 | `api/main.py` 修改 | P0 |

**验收标准**: 能启动服务，调用 `/api/memory/profile` 返回空画像，能保存/读取画像数据。

### Phase 2: 记忆集成 (2-3 天)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 修改 trip.py 路由 | 集成 MemoryService | P1 |
| 修改 trip_planner_agent.py | 注入偏好和历史到 prompt | P1 |
| 行程保存逻辑 | 自动保存行程记录 | P1 |
| 对话记录逻辑 | 自动记录对话历史 | P1 |
| 偏好自动提取 | 从行程推断偏好 | P1 |
| 前端传递 user_id/session_id | 添加请求头 | P1 |

**验收标准**: 规划行程后能保存记录，再次规划同一城市时 Agent 能参考历史记录避免重复推荐。

### Phase 3: RAG 基础 (2-3 天)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 安装 ChromaDB + embedding | 依赖安装 | P2 |
| 创建 KnowledgeBase | `rag/knowledge_base.py` | P2 |
| 创建 RAG Pipeline | `rag/pipeline.py` | P2 |
| 创建 RAG API 路由 | `api/routes/rag.py` | P2 |
| 准备示例知识库 | `data/knowledge/` 示例文件 | P2 |

**验收标准**: 能通过 API 导入知识文档，能检索到相关结果。

### Phase 4: RAG 集成 (2-3 天)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 修改 trip_planner_agent.py | Planner 调用 RAG 检索 | P2 |
| 优化 prompt 模板 | 注入 RAG 上下文 | P2 |
| 行程记录回写知识库 | 优质行程自动入库 | P2 |

**验收标准**: 规划行程时 RAG 检索结果出现在 prompt 中，行程质量有可感知的提升。

### Phase 5: 前端增强 (3-5 天)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 我的行程页面 | `History.vue` | P3 |
| 用户设置页面 | `Settings.vue` (偏好设置) | P3 |
| 收藏功能 | 收藏按钮 + 收藏列表 | P3 |
| 多轮对话优化 | 支持"换个景点"等交互 | P3 |
| 反馈系统 | 评分 + 评论 | P3 |

### Phase 6: 优化与维护 (持续)

| 任务 | 产出 | 优先级 |
|------|------|--------|
| 消除硬编码路径 | `config.py` 使用相对路径 | P3 |
| 添加单元测试 | 测试覆盖 | P4 |
| Agent 反思验证 | 行程自动校验 | P3 |
| 迁移到 PostgreSQL | 生产环境升级 | 未来 |

---

## 9. 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| Embedding 模型加载慢 (BGE-m3 ~2GB) | 首次启动慢 | 启动时预加载模型，使用模型缓存 |
| ChromaDB 性能瓶颈 | 大规模检索慢 | 初期数据量小无影响；后期可迁移到 Milvus |
| SQLite 并发限制 | 多用户场景写冲突 | 当前为个人使用无影响；后期升级 PostgreSQL |
| Prompt 过长超出上下文窗口 | LLM 截断信息 | 控制 RAG 结果数量 (Top-K=3-5)，使用摘要压缩 |
| 隐私数据泄露 | 用户画像敏感信息 | 不存储真实身份信息，仅存偏好标签 |
| HelloAgents 框架兼容性 | 路径注入可能失效 | 保留回退机制，RAG/记忆作为可选模块 |
| 知识库维护成本 | 知识过期/质量差 | 建立知识审核机制，支持手动更新 |

---

## 附录

### A. 配置文件扩展 (`backend/.env`)

```ini
# === RAG 配置 ===
RAG_ENABLED=true
EMBEDDING_PROVIDER=local          # local | openai
EMBEDDING_MODEL=BAAI/bge-m3       # 本地模型名称 (local 模式)
RAG_TOP_K=5                       # 默认检索数量
RAG_CHUNK_SIZE=512                # 分块大小
RAG_CHUNK_OVERLAP=50              # 分块重叠

# === 数据库配置 ===
DATABASE_URL=sqlite:///./data/trip_memory.db
CHROMA_DB_PATH=./data/chroma_db

# === 知识库目录 ===
KNOWLEDGE_DIR=./data/knowledge
```

### B. 前端请求头约定

```typescript
// frontend/src/services/api.ts
const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 600000,
})

// 自动附加用户标识
api.interceptors.request.use((config) => {
  config.headers['X-User-Id'] = localStorage.getItem('userId') || generateUserId()
  config.headers['X-Session-Id'] = sessionStorage.getItem('sessionId') || generateSessionId()
  return config
})
```

### C. 示例攻略文件格式

```markdown
# 北京3日游经典路线

## 概述
北京作为中国的首都，拥有丰富的历史文化遗产和现代化都市风貌。
建议游玩天数3-5天，最佳季节为春秋两季。

## Day 1: 历史文化之旅

### 上午: 故宫博物院
- 开放时间: 8:30-17:00 (周一闭馆)
- 门票: 60元 (旺季)
- 游览时长: 3-4小时
- 建议路线: 午门 → 太和殿 → 乾清宫 → 御花园

### 下午: 景山公园 + 北海公园
- 景山门票: 2元
- 从景山万春亭可俯瞰故宫全景
- 北海公园游览白塔、五龙亭

### 晚上: 王府井步行街
- 推荐美食: 全聚德烤鸭、东来顺涮羊肉

## Day 2: 长城之旅
...

## Day 3: 现代北京
...
```
