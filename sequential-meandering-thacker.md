# RAG 与记忆系统搬迁实施计划

> **目标**: 将 hello-agents 的 RAG 和记忆系统复制到 trip-planner 项目中，做成独立本地代码
> **日期**: 2026-06-16

---

## 一、方案概述

将 hello-agents 的以下模块复制到 trip-planner 项目中：
- **RAG 系统**: Embedding + Pipeline + Qdrant 存储 + RAGTool
- **记忆系统**: MemoryManager + 4种记忆类型 (Working/Episodic/Semantic/Perceptual) + SQLite/Qdrant 存储
- **上下文构建器**: ContextBuilder (GSSC 流水线)
- **数据库配置**: database_config.py

**不依赖 hello-agents 项目的任何导入** — 所有代码复制到 `backend/app/hello_agents/` 目录下。

---

## 二、文件清单

### 从 hello-agents 复制的文件

| 来源 (hello-agents) | 目标 (trip-planner) | 说明 |
|---|---|---|
| `src/hello_agents/memory/base.py` | `backend/app/hello_agents/memory/base.py` | MemoryItem, MemoryConfig, BaseMemory |
| `src/hello_agents/memory/__init__.py` | `backend/app/hello_agents/memory/__init__.py` | 记忆模块导出 |
| `src/hello_agents/memory/manager.py` | `backend/app/hello_agents/memory/manager.py` | MemoryManager |
| `src/hello_agents/memory/embedding.py` | `backend/app/hello_agents/memory/embedding.py` | 统一 Embedding |
| `src/hello_agents/memory/rag/__init__.py` | `backend/app/hello_agents/memory/rag/__init__.py` | RAG 模块导出 |
| `src/hello_agents/memory/rag/pipeline.py` | `backend/app/hello_agents/memory/rag/pipeline.py` | RAG 核心管线 |
| `src/hello_agents/memory/rag/document.py` | `backend/app/hello_agents/memory/rag/document.py` | 文档处理 |
| `src/hello_agents/memory/types/working.py` | `backend/app/hello_agents/memory/types/working.py` | 工作记忆 |
| `src/hello_agents/memory/types/episodic.py` | `backend/app/hello_agents/memory/types/episodic.py` | 情景记忆 |
| `src/hello_agents/memory/types/semantic.py` | `backend/app/hello_agents/memory/types/semantic.py` | 语义记忆 |
| `src/hello_agents/memory/types/perceptual.py` | `backend/app/hello_agents/memory/types/perceptual.py` | 感知记忆 |
| `src/hello_agents/memory/types/__init__.py` | `backend/app/hello_agents/memory/types/__init__.py` | 记忆类型导出 |
| `src/hello_agents/memory/storage/__init__.py` | `backend/app/hello_agents/memory/storage/__init__.py` | 存储层导出 |
| `src/hello_agents/memory/storage/qdrant_store.py` | `backend/app/hello_agents/memory/storage/qdrant_store.py` | Qdrant 向量存储 |
| `src/hello_agents/memory/storage/document_store.py` | `backend/app/hello_agents/memory/storage/document_store.py` | SQLite 文档存储 |
| `src/hello_agents/memory/storage/neo4j_store.py` | `backend/app/hello_agents/memory/storage/neo4j_store.py` | Neo4j 图存储 (可选) |
| `src/hello_agents/tools/buildtin/rag_tool.py` | `backend/app/hello_agents/tools/buildtin/rag_tool.py` | RAG Tool |
| `src/hello_agents/core/database_config.py` | `backend/app/hello_agents/core/database_config.py` | 数据库配置 |
| `src/hello_agents/context/builder.py` | `backend/app/hello_agents/context/builder.py` | 上下文构建器 |

### 需要修改的文件

| 文件 | 修改内容 |
|---|---|
| `backend/requirements.txt` | 添加 qdrant-client, sentence-transformers, markitdown, pypdf |
| `backend/app/config.py` | 添加 RAG/记忆配置项 |
| `backend/app/agents/trip_planner_agent.py` | Planner Agent 集成 RAG 检索 |
| `backend/.env` | 添加 EMBED/QDRANT/RAG 环境变量 |

### 需要新建的文件

| 文件 | 说明 |
|---|---|
| `backend/app/api/routes/rag.py` | RAG 管理 API 路由 |
| `backend/app/api/routes/memory.py` | 记忆管理 API 路由 |
| `backend/app/api/__init__.py` | 注册新路由 |
| `backend/data/knowledge/guides/` | 示例攻略文件目录 |

---

## 三、实施步骤

### Step 1: 安装依赖

```bash
cd backend
pip install qdrant-client sentence-transformers markitdown pypdf
```

启动本地 Qdrant:
```bash
# 方式1: Docker (推荐)
docker run -d -p 6333:6333 -p 6334:6334 --name qdrant qdrant/qdrant

# 方式2: 内存模式 (开发调试用，不需要启动服务)
# QdrantClient 支持 :memory: 模式，适合开发阶段
```

### Step 2: 复制文件并修正导入

将所有文件复制到目标位置后，**修正所有裸导入**。hello-agents 中的导入路径需要修正为相对于 `backend/app/hello_agents/` 的路径：

```python
# 原始 (hello-agents):
from memory.base import MemoryItem
from memory.rag.pipeline import create_rag_pipeline
from memory.embedding import get_text_embedder
from memory.storage.qdrant_store import QdrantVectorStore
from tools.buildtin.rag_tool import RAGTool
from core.database_config import get_database_config

# 修正后 (trip-planner):
from ...hello_agents.memory.base import MemoryItem
from ...hello_agents.memory.rag.pipeline import create_rag_pipeline
from ...hello_agents.memory.embedding import get_text_embedder
from ...hello_agents.memory.storage.qdrant_store import QdrantVectorStore
from ...hello_agents.tools.buildtin.rag_tool import RAGTool
from ...hello_agents.core.database_config import get_database_config
```

每个文件内部的 `sys.path.insert` 和相对导入都需要修正为相对于 `backend/app/` 的路径。

### Step 3: 创建 RAG 管理 API (`backend/app/api/routes/rag.py`)

提供以下端点:
- `POST /api/rag/document` — 添加文档到知识库
- `POST /api/rag/text` — 添加文本到知识库
- `GET /api/rag/search` — 搜索知识库
- `POST /api/rag/ask` — 智能问答
- `GET /api/rag/stats` — 知识库统计
- `GET /api/rag/load` — 从目录批量加载

### Step 4: 创建记忆管理 API (`backend/app/api/routes/memory.py`)

提供以下端点:
- `GET /api/memory/profile` — 获取用户画像
- `POST /api/memory/profile` — 创建/更新用户画像
- `GET /api/memory/trips` — 获取历史行程
- `POST /api/memory/trips/{id}/feedback` — 提交行程反馈
- `GET /api/memory/conversation/{session_id}` — 获取对话历史

### Step 5: 修改 Trip Planner Agent 集成 RAG

在 `trip_planner_agent.py` 中:
1. 初始化 RAGTool 实例
2. 在 Planner Agent 调用前，用 RAG 检索相关攻略知识
3. 将 RAG 上下文注入到 Planner 的 prompt 中

### Step 6: 创建示例攻略数据

在 `backend/data/knowledge/guides/` 下创建示例 Markdown 文件:
- `beijing_3days.md` — 北京3日游经典路线
- `shanghai_2days.md` — 上海2日游经典路线

### Step 7: 注册路由 & 配置环境变量

在 `backend/app/api/main.py` 中注册新路由，在 `.env` 中添加必要的环境变量。

---

## 四、风险与注意事项

| 风险 | 缓解措施 |
|------|---------|
| Neo4j 依赖在 semantic memory 中是硬依赖 | SemanticMemory 初始化时加 try/except，Neo4j 不可用时仅使用向量检索 |
| MarkItDown 依赖较重 | 已有 fallback_text_reader 兜底，markitdown 为可选依赖 |
| Qdrant 本地服务未启动 | 使用 Qdrant 内存模式或本地文件模式开发 |
| 导入路径修正遗漏 | 复制后全局搜索所有 `from memory.` / `from tools.` / `from core.` 逐一修正 |

---

## 五、验收标准

1. `backend/app/hello_agents/` 目录下包含所有复制的模块
2. 项目能正常启动，无导入错误
3. `/api/rag/stats` 能返回知识库统计
4. `/api/rag/document` 能添加文档
5. `/api/rag/search` 能检索相关结果
6. 行程规划时 RAG 检索结果被注入到 Planner prompt 中
7. 记忆系统能正常保存/读取用户画像和行程记录
