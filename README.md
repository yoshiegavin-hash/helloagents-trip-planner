# HelloAgents 智能旅行助手 🌍✈️

基于多智能体 + RAG 架构的智能旅行规划助手，集成高德地图 MCP 服务、向量知识库、用户记忆系统，提供个性化旅行计划生成与智能行程优化。

## ✨ 功能特点

### 核心能力
- 🤖 **多智能体协作**：景点搜索、天气查询、酒店推荐、行程规划 4 个 Agent 并行工作
- 🗺️ **高德地图集成**：通过 MCP 协议接入 17 项地图服务（POI 搜索、路线规划、天气等）
- 🧠 **RAG 知识库**：Qdrant 向量数据库 + 本地攻略文档，检索增强生成
- 💬 **智能对话优化**：支持问答/对比总结/行程修改，Agent 能理解意图并做出正确响应
- 🎨 **现代化前端**：Vue 3 + TypeScript + Vite + Ant Design Vue，响应式设计

### 用户功能
- 📝 旅行计划生成（城市、日期、天数、交通/住宿偏好、旅行风格标签）
- 💬 聊天式行程优化（自然语言交互，Agent 自动判断意图）
- 🗺️ 高德地图可视化（行程路线标记、景点分布）
- 📸 景点照片（Unsplash API）
- 📋 行程 PDF 导出
- ❤️ 收藏管理（收藏行程、景点、酒店、餐厅）
- 📜 历史记录
- 🏗️ 知识库管理后台（上传/导入/搜索/删除攻略文档）
- 🧠 用户记忆系统（偏好学习、历史上下文）

## 🏗️ 技术栈

### 后端
| 组件 | 技术 |
|------|------|
| API 框架 | FastAPI + Uvicorn |
| 多智能体 | HelloAgents (SimpleAgent) |
| LLM | 通义千问 qwen3.6-plus (DashScope) |
| 向量数据库 | Qdrant (Docker) |
| Embedding | sentence-transformers (本地) |
| MCP 工具 | amap-mcp-server (高德地图) |
| 用户记忆 | SQLite + Qdrant |
| 图片 API | Unsplash |

### 前端
| 组件 | 技术 |
|------|------|
| 框架 | Vue 3 + TypeScript |
| 构建工具 | Vite 6 |
| UI 组件 | Ant Design Vue 4 |
| 地图 | 高德地图 JS API |
| HTTP 客户端 | Axios |
| 路由 | Vue Router 4 |
| PDF 导出 | jsPDF + html2canvas |

## 📁 项目结构

```
helloagents-trip-planner/
├── backend/
│   ├── app/
│   │   ├── agents/
│   │   │   └── trip_planner_agent.py    # 多智能体旅行规划系统
│   │   ├── api/
│   │   │   ├── main.py                  # FastAPI 入口
│   │   │   └── routes/
│   │   │       ├── trip.py              # 旅行规划 API（支持意图路由）
│   │   │       ├── map.py               # 地图/天气/路线 API
│   │   │       ├── poi.py               # POI 搜索 API
│   │   │       ├── rag.py               # RAG 知识库 API
│   │   │       ├── admin.py             # 知识库管理后台 API
│   │   │       └── memory.py            # 用户记忆 API
│   │   ├── models/
│   │   │   └── schemas.py               # 请求/响应数据模型
│   │   ├── services/
│   │   │   ├── amap_service.py          # 高德地图服务
│   │   │   ├── llm_service.py           # LLM 服务
│   │   │   └── unsplash_service.py      # 图片服务
│   │   ├── hello_agents/                # HelloAgents 框架（本地源码）
│   │   │   ├── agents/                  # SimpleAgent 实现
│   │   │   ├── core/                    # 核心组件（LLM、配置）
│   │   │   ├── memory/                  # 记忆系统
│   │   │   │   ├── rag/                 # RAG 管道（文档处理、向量索引）
│   │   │   │   ├── storage/             # 存储（Qdrant、Neo4j）
│   │   │   │   └── types/               # 记忆类型（语义、情景、感知）
│   │   │   └── tools/                   # 工具系统（MCP 协议）
│   │   └── config.py                    # 配置管理
│   ├── data/knowledge/                  # RAG 知识库
│   │   ├── guides/                      # 城市攻略攻略（.md）
│   │   ├── attractions/                 # 景点信息
│   │   ├── food/                        # 美食攻略
│   │   └── transport/                   # 交通指南
│   ├── requirements.txt
│   ├── .env
│   └── run.py                           # 启动脚本
├── frontend/
│   ├── src/
│   │   ├── views/
│   │   │   ├── Home.vue                 # 首页（旅行需求输入）
│   │   │   ├── Result.vue               # 结果页（行程展示+聊天优化）
│   │   │   ├── Admin.vue                # 知识库管理后台
│   │   │   ├── Favorites.vue            # 收藏管理
│   │   │   ├── History.vue              # 历史记录
│   │   │   └── Settings.vue             # 设置
│   │   ├── services/
│   │   │   ├── api.ts                   # API 客户端
│   │   │   └── memory.ts                # 记忆系统前端
│   │   ├── types/index.ts               # TypeScript 类型定义
│   │   ├── App.vue
│   │   └── main.ts
│   ├── vite.config.ts                   # Vite 配置（代理 → 8001）
│   └── package.json
└── README.md
```

## 🚀 快速开始

### 前提条件

- Python 3.10+
- Node.js 16+
- Docker Desktop（运行 Qdrant 向量数据库）
- 高德地图 API 密钥（[Web 服务](https://lbs.amap.com/api/webservice/guide/create-project) + [Web 端 JS API](https://lbs.amap.com/api/javascript-api-v2/guide/prepare)）
- 通义千问 API 密钥（[DashScope](https://dashscope.console.aliyun.com/)）
- Unsplash API 密钥（可选，用于景点照片）

### 1. 启动 Qdrant

```bash
docker run -d --name qdrant -p 6333:6333 -p 6334:6334 -v qdrant_data:/qdrant/storage qdrant/qdrant:latest
```

> 验证：`curl http://localhost:6333/collections` 应返回 `{"status":"ok"}`

### 2. 后端安装

```bash
cd backend

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate    # Windows
# source venv/bin/activate  # macOS/Linux

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
# 编辑 .env 文件，填入以下必要配置：
```

**.env 必要配置：**
```ini
# LLM 配置
LLM_API_KEY=your_dashscope_api_key
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_ID=qwen3.6-plus

# 高德地图
AMAP_API_KEY=your_amap_api_key

# 服务器
PORT=8001
CORS_ORIGINS=http://localhost:5173,http://localhost:3000

# Unsplash（可选）
UNSPLASH_ACCESS_KEY=your_unsplash_key
```

**启动后端：**
```bash
python run.py
# 或使用 uvicorn:
uvicorn app.api.main:app --reload --host 0.0.0.0 --port 8001
```

### 3. 前端安装

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

打开浏览器访问 **http://localhost:5173**

## 📝 使用指南

### 生成旅行计划

1. 在首页填写旅行信息：目的地城市、日期、天数、交通/住宿偏好、旅行风格标签
2. 点击"生成旅行计划"
3. 系统将：
   - RAG 检索相关攻略知识
   - 4 个 Agent 并行工作（景点搜索、天气查询、酒店推荐）
   - 行程规划 Agent 整合所有信息生成完整行程

### 聊天式行程优化

生成行程后，在结果页底部有聊天输入框。你可以用自然语言与 Agent 交互：

| 用户输入示例 | Agent 行为 | 模式 |
|-------------|-----------|------|
| "之前的酒店有哪些？价位怎样？" | 自然语言回答，不替换行程 | **QA 问答** |
| "对比一下新旧行程的酒店差异" | 自然语言对比总结 | **QA 问答** |
| "换一个更便宜的酒店" | 重新搜索并生成新行程 | **优化行程** |
| "加一个博物馆" | 重新规划，包含新要求 | **优化行程** |

**意图识别原理：** Agent 根据用户输入中的关键词自动判断意图：
- 包含"哪些/什么/对比/比较/总结/价格/之前"等 → QA 模式（不调用外部 API，直接用上下文回答）
- 其余情况 → 优化模式（重新调用工具生成新行程）

### 知识库管理

1. 访问 `/admin` 页面（或点击导航栏"管理"）
2. 支持的操作：
   - 拖拽上传 `.md` 攻略文件
   - 批量导入 `data/knowledge` 目录下的所有文件
   - 搜索预览（测试向量检索效果）
   - 删除已入库文档
   - 查看统计面板（向量数、文件数、分类统计）

### 收藏与历史

- **收藏**：在结果页点击心形图标收藏行程，或收藏单个景点/酒店/餐厅
- **历史**：查看过往生成的旅行计划
- **设置**：管理用户偏好

## 🔧 核心实现

### 多智能体架构

```
┌─────────────────────────────────────────────────┐
│              MultiAgentTripPlanner               │
├─────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌────────────┐  ┌───────────┐ │
│  │ 景点搜索Agent│  │ 天气查询Agent│  │酒店推荐Agent│ │
│  │  (MCP工具)  │  │  (MCP工具)  │  │ (MCP工具)  │ │
│  └──────┬──────┘  └─────┬──────┘  └─────┬─────┘ │
│         └───────────────┼───────────────┘        │
│                     ┌───▼────┐                   │
│                     │行程规划 │                   │
│                     │ Agent  │                   │
│                     └────────┘                   │
└─────────────────────────────────────────────────┘
```

### 意图路由

```
用户输入 → 前端关键词检测 → intent_type
  ├─ qa (问答)     → _answer_question() → LLM 用 QA prompt 自然语言回答
  ├─ optimize      → plan_trip()        → 完整多智能体流程 + 旧行程上下文
  └─ new           → plan_trip()        → 完整多智能体流程
```

### MCP 工具列表

Agent 可自动调用的 17 项高德地图服务：
- `maps_text_search` — POI 文本搜索
- `maps_around_search` — 周边搜索
- `maps_weather` — 天气查询
- `maps_direction_walking/driving/transit` — 步行/驾车/公共交通路线
- `maps_bicycling` — 骑行路线
- `maps_distance` — 距离测量
- `maps_geo` / `maps_regeocode` — 地理编码/逆地理编码
- `maps_ip_location` — IP 定位
- `maps_search_detail` — 详情搜索

## 📄 API 文档

启动后端后访问：
- **Swagger**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

### 主要端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/trip/plan` | 生成旅行计划（支持 intent_type: new/optimize/qa） |
| GET | `/api/map/poi` | 搜索 POI |
| GET | `/api/map/weather` | 查询天气 |
| POST | `/api/map/route` | 规划路线 |
| GET | `/api/poi/photo` | 获取景点照片 |
| POST | `/api/rag/document` | 添加文档到知识库 |
| GET | `/api/rag/search` | 搜索知识库 |
| GET | `/api/admin/knowledge/stats` | 知识库统计 |
| POST | `/api/admin/knowledge/upload` | 上传攻略文件 |
| GET/POST | `/api/memory/*` | 用户记忆管理 |

## ⚠️ 已知问题

### Windows Docker Desktop + Qdrant HTTP 502

在 Windows 环境下，qdrant-client 默认的 httpx 库与 Docker Desktop 端口转发有兼容性问题（返回 502 Bad Gateway）。已在 `qdrant_store.py` 中修复：

```python
# 本地连接使用 gRPC 模式
QdrantClient(host="localhost", port=6333, prefer_grpc=True)
```

### 端口说明

- 前端：5173
- 后端：8001（8000 端口在某些 Windows 环境下可能被占用）
- Qdrant：6333 (HTTP) / 6334 (gRPC)

如需修改，编辑：
- `backend/.env` → `PORT=8001`
- `frontend/vite.config.ts` → `target: 'http://localhost:8001'`
- `frontend/src/services/api.ts` → 默认地址

## 🤝 贡献指南

欢迎提交 Pull Request 或 Issue!

## 📜 开源协议

CC BY-NC-SA 4.0

## 🙏 致谢

- [HelloAgents](https://github.com/datawhalechina/Hello-Agents) — 智能体教程
- [HelloAgents 框架](https://github.com/jjyaoao/HelloAgents) — 智能体框架
- [高德地图开放平台](https://lbs.amap.com/) — 地图服务
- [amap-mcp-server](https://github.com/sugarforever/amap-mcp-server) — 高德地图 MCP 服务器
- [Qdrant](https://qdrant.tech/) — 向量数据库
- [通义千问](https://dashscope.console.aliyun.com/) — LLM 服务

---

**HelloAgents 智能旅行助手** — 让旅行计划变得简单而智能 🌈
