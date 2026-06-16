# HelloAgents 智能旅行规划助手 - 项目功能总结

## 一、项目概览

**HelloAgents 智能旅行规划助手** 是一个基于 AI 多智能体协作的旅行规划 Web 应用。用户输入目的地城市、日期、偏好等信息，系统通过多个 AI Agent 协同工作，自动生成包含景点、天气、酒店、餐饮、预算在内的完整旅行计划。

| 层级 | 技术栈 |
|------|--------|
| **前端** | Vue 3 + TypeScript + Ant Design Vue + Vue Router + 高德地图 JS API |
| **后端** | Python + FastAPI + Uvicorn + Pydantic |
| **AI 框架** | HelloAgents（本地 `D:\AI_code\hello-agents` 源码） |
| **LLM** | MyLLM（支持 OpenAI / Ollama / ModelScope 等多种后端） |
| **外部 API** | 高德地图 MCP Server、Unsplash 图片 API |

---

## 二、项目结构

```
helloagents-trip-planner/
├── backend/                          # 后端服务
│   ├── run.py                        # 启动入口 (uvicorn)
│   ├── requirements.txt              # Python 依赖
│   └── app/
│       ├── config.py                 # 配置管理 (.env → Settings)
│       ├── models/
│       │   └── schemas.py            # Pydantic 请求/响应模型
│       ├── api/
│       │   ├── main.py               # FastAPI 主应用 (CORS/路由注册/生命周期)
│       │   └── routes/
│       │       ├── trip.py           # /api/trip/*   旅行规划
│       │       ├── poi.py            # /api/poi/*    POI 搜索与图片
│       │       └── map.py            # /api/map/*    地图服务(POI/天气/路线)
│       ├── agents/
│       │   └── trip_planner_agent.py # 多智能体旅行规划核心
│       └── services/
│           ├── amap_service.py       # 高德地图 MCP 服务封装
│           ├── llm_service.py        # LLM 服务 (MyLLM 封装)
│           └── unsplash_service.py   # Unsplash 图片搜索
│
└── frontend/                         # 前端应用
    ├── package.json                  # Node 依赖
    └── src/
        ├── main.ts                   # 入口 (Vue App + Router + Antd)
        ├── App.vue                   # 根布局 (Header + Content + Footer)
        ├── types/
        │   └── index.ts              # TypeScript 类型定义
        ├── services/
        │   └── api.ts                # Axios HTTP 客户端
        └── views/
            ├── Home.vue              # 首页 - 旅行需求表单
            └── Result.vue            # 结果页 - 行程展示/编辑/导出
```

---

## 三、前端功能

### 3.1 路由

前端有两个页面，由 Vue Router 管理：

| 路由 | 组件 | 功能 |
|------|------|------|
| `/` | `Home.vue` | 旅行需求输入表单 |
| `/result` | `Result.vue` | 旅行计划展示与编辑 |

### 3.2 首页 (`Home.vue`)

用户在此填写旅行需求，表单分三步：

1. **目的地与日期** — 城市名 + 起止日期（自动计算旅行天数）
2. **偏好设置** — 交通方式、住宿偏好、旅行标签（历史文化/自然风光/美食/购物/艺术/休闲）
3. **额外要求** — 自由文本输入（如"想去看升旗"）

提交后：
- 显示加载进度条（模拟四阶段：搜索景点 → 查询天气 → 推荐酒店 → 生成行程）
- 调用后端 `POST /api/trip/plan` 接口
- 成功后将旅行计划存入 `sessionStorage`，跳转到 `/result`

### 3.3 结果页 (`Result.vue`)

展示完整的旅行计划，功能包括：

- **侧边导航** — 快速跳转到概览、预算、地图、每日行程、天气
- **行程概览** — 城市、日期、总体建议
- **预算明细** — 景点门票 / 酒店 / 餐饮 / 交通 / 总费用
- **景点地图** — 基于高德地图 JS API 的交互式地图，标注所有景点位置并绘制每日路线
- **每日行程** — 可折叠面板，展示每天的景点、酒店、餐饮
  - 景点卡片：图片、地址、游览时长、描述、评分、票价
  - 支持 **编辑模式**：修改景点信息、调整顺序、删除景点
- **天气信息** — 每日白天/夜间天气、温度、风向风力
- **导出功能** — 导出为 PNG 图片 或 PDF（通过 html2canvas + jsPDF）
- **景点图片** — 页面加载时调用 `GET /api/poi/photo` 从 Unsplash 获取景点配图

---

## 四、后端 API

### 4.1 FastAPI 主应用 (`main.py`)

```
FastAPI App
├── CORS 中间件 (允许 localhost:5173 等前端地址)
├── 路由注册: /api/trip/*, /api/poi/*, /api/map/*
├── 启动事件: 打印配置 + 验证 .env 配置完整性
└── 根路径 / 和 /health 健康检查
```

### 4.2 API 端点一览

| 方法 | 路径 | 功能 | 请求体 | 响应模型 |
|------|------|------|--------|----------|
| `POST` | `/api/trip/plan` | **生成旅行计划**（核心接口） | `TripRequest` | `TripPlanResponse` |
| `GET` | `/api/trip/health` | 旅行规划服务健康检查 | — | JSON |
| `GET` | `/api/poi/detail/{poi_id}` | 获取 POI 详情 | — | `POIDetailResponse` |
| `GET` | `/api/poi/search` | 搜索 POI | query params | JSON |
| `GET` | `/api/poi/photo` | 从 Unsplash 获取景点图片 | `name` query param | JSON |
| `GET` | `/api/map/poi` | POI 搜索（高德） | query params | `POISearchResponse` |
| `GET` | `/api/map/weather` | 天气查询（高德） | `city` query param | `WeatherResponse` |
| `POST` | `/api/map/route` | 路线规划（高德） | `RouteRequest` | `RouteResponse` |
| `GET` | `/api/map/health` | 地图服务健康检查 | — | JSON |
| `GET` | `/` | 应用信息 | — | JSON |
| `GET` | `/health` | 全局健康检查 | — | JSON |

### 4.3 数据模型 (`schemas.py`)

核心 Pydantic 模型：

```
TripRequest          → 用户输入（城市、日期、天数、交通、住宿、偏好、额外要求）
TripPlan             → 完整旅行计划（城市、日期范围、每日行程、天气、建议、预算）
  DayPlan            → 单日行程（日期、描述、交通、住宿、酒店、景点、餐饮）
    Attraction       → 景点（名称、地址、经纬度、游览时长、描述、类别、票价）
    Meal             → 餐饮（类型、名称、地址、描述、费用）
    Hotel            → 酒店（名称、地址、经纬度、价格范围、评分、类型）
  WeatherInfo        → 天气（日期、白天/夜间天气、温度、风向风力）
  Budget             → 预算（景点/酒店/餐饮/交通各项费用及总计）
RouteInfo            → 路线信息（距离、时间、类型、描述）
POIInfo              → POI 信息（ID、名称、类型、地址、经纬度）
```

---

## 五、多智能体协作机制（核心）

### 5.1 Agent 架构

系统包含 **4 个专业 Agent**，基于 HelloAgents 框架的 `MySimpleAgent`：

| Agent | 系统角色 | 绑定工具 | 职责 |
|-------|---------|----------|------|
| **景点搜索专家** | `attraction_agent` | 高德地图 MCP (`maps_text_search`) | 根据城市和用户偏好搜索景点 |
| **天气查询专家** | `weather_agent` | 高德地图 MCP (`maps_weather`) | 查询旅行期间的天气 |
| **酒店推荐专家** | `hotel_agent` | 高德地图 MCP (`maps_text_search`) | 根据城市和住宿偏好搜索酒店 |
| **行程规划专家** | `planner_agent` | 无工具（纯文本生成） | 整合以上信息，生成完整 JSON 旅行计划 |

### 5.2 Agent 调用流程

```
用户提交表单 (TripRequest)
       │
       ▼
POST /api/trip/plan
       │
       ▼
trip.py 路由处理
       │
       ▼
get_trip_planner_agent() ── 获取单例 MultiAgentTripPlanner
       │
       ▼
agent.plan_trip(request)
       │
       ├── 步骤1: attraction_agent.run(query) ──→ 调用高德 MCP 搜索景点
       │        query = "[TOOL_CALL:amap_maps_text_search:keywords=历史文化,city=北京]"
       │
       ├── 步骤2: weather_agent.run(query) ──→ 调用高德 MCP 查询天气
       │        query = "请查询北京的天气信息"
       │
       ├── 步骤3: hotel_agent.run(query) ──→ 调用高德 MCP 搜索酒店
       │        query = "请搜索北京的经济型酒店"
       │
       ├── 步骤4: planner_agent.run(query) ──→ 整合所有信息生成 JSON
       │        query = 包含基本信息 + 景点结果 + 天气结果 + 酒店结果的组合提示词
       │
       ▼
_parse_response(planner_response) ──→ 从 Agent 回复中提取 JSON → 解析为 TripPlan
       │
       ▼
返回 TripPlanResponse 给前端
```

### 5.3 Agent 如何调用工具

HelloAgents 框架使用特殊的 `[TOOL_CALL:...]` 语法让 LLM 调用外部工具。

以景点搜索为例，每个 Agent 的 `system_prompt` 中都写明了工具调用格式：

```
[TOOL_CALL:amap_maps_text_search:keywords=历史文化,city=北京]
```

当 LLM 输出这种格式时，HelloAgents 框架会：
1. 识别 `[TOOL_CALL:...]` 模式
2. 解析出工具名 `amap_maps_text_search` 和参数 `keywords=历史文化,city=北京`
3. 调用高德地图 MCP Server 的对应工具
4. 将工具返回结果注入到对话中
5. LLM 基于工具结果生成最终回复

MCP (Model Context Protocol) Server 通过 `uvx amap-mcp-server` 启动，是一个独立进程，提供高德地图的各种 API 封装（POI 搜索、路线规划、天气查询等）。

### 5.4 容错机制

- **解析失败**：如果 Agent 返回的 JSON 无法解析，系统自动调用 `_create_fallback_plan()` 生成备用行程（使用占位数据，保证用户始终能得到响应）
- **单例模式**：`MultiAgentTripPlanner`、`AmapService`、`MyLLM` 均采用单例模式，避免重复初始化 MCP 连接和 LLM

---

## 六、前后端协作流程

```
┌─────────────────────────────────────────────────────────────────────┐
│                          浏览器 (前端)                               │
│                                                                     │
│  Home.vue ───────────────────────────────────┐                     │
│  ┌──────────────────────────────────────┐    │                     │
│  │ 用户填写: 城市、日期、偏好...         │    │                     │
│  │ 点击 "开始规划我的旅行"               │    │                     │
│  └──────────────────────────────────────┘    │                     │
│                                              ▼                     │
│                                     api.ts (Axios)                 │
│                                     POST /api/trip/plan            │
│                                     body: TripFormData             │
│                                               │                    │
└───────────────────────────────────────────────┼────────────────────┘
                                                │ HTTP JSON
                                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                       FastAPI 后端 (localhost:8000)                  │
│                                                                     │
│  trip.py: POST /api/trip/plan                                       │
│       │                                                             │
│       ▼                                                             │
│  get_trip_planner_agent() ── MultiAgentTripPlanner (单例)           │
│       │                                                             │
│       ├── attraction_agent.run() ──→ HelloAgents LLM + 高德 MCP    │
│       ├── weather_agent.run() ─────→ HelloAgents LLM + 高德 MCP    │
│       ├── hotel_agent.run() ───────→ HelloAgents LLM + 高德 MCP    │
│       └── planner_agent.run() ─────→ HelloAgents LLM (纯文本)      │
│              │                                                        │
│              ▼                                                        │
│       _parse_response() ── JSON → TripPlan (Pydantic)              │
│              │                                                        │
│              ▼                                                        │
│       return TripPlanResponse(success=True, data=tripPlan)          │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
                                                │
                                                ▼ HTTP JSON
┌─────────────────────────────────────────────────────────────────────┐
│                          浏览器 (前端)                               │
│                                                                     │
│  api.ts 收到 TripPlanResponse                                       │
│       │                                                             │
│       ▼                                                             │
│  sessionStorage.setItem('tripPlan', JSON)                          │
│  router.push('/result') ───────────────────────────────┐            │
│                                                         │            │
│  Result.vue 读取 sessionStorage                         │            │
│       │                                                 │            │
│       ├── 渲染行程概览、预算、每日行程、天气              │            │
│       ├── fetch /api/poi/photo ──→ Unsplash 获取景点图片│            │
│       ├── initMap() ──→ 高德地图 JS API 渲染景点地图    │            │
│       └── 支持编辑 / 导出图片 / 导出 PDF                │            │
│                                                         │            │
└─────────────────────────────────────────────────────────┼────────────┘
                                                          │
                                                          │ 再次请求
                                                          ▼
┌─────────────────────────────────────────────────────────────────────┐
│  GET /api/poi/photo?name=故宫 ──→ unsplash_service.search_photos() │
│  GET /api/map/route ──────────→ amap_service.plan_route()          │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 七、外部服务依赖

| 服务 | 用途 | 配置方式 |
|------|------|----------|
| **高德地图 MCP Server** | POI 搜索、路线规划、天气查询（后端 Agent 调用） | `AMAP_API_KEY` 环境变量 → `uvx amap-mcp-server` |
| **高德地图 JS API** | 前端地图渲染、景点标注、路线绘制 | `VITE_AMAP_WEB_JS_KEY` 环境变量 |
| **Unsplash API** | 景点配图搜索 | `UNSPLASH_ACCESS_KEY` / `UNSPLASH_SECRET_KEY` |
| **LLM (MyLLM)** | 所有 Agent 的智能推理核心 | `LLM_API_KEY` / `OPENAI_API_KEY` + `LLM_BASE_URL` + `LLM_MODEL_ID` |

---

## 八、配置管理

后端通过 `app/config.py` 的 `Settings` 类（基于 `pydantic-settings`）管理所有配置：

```
.env 文件
   │
   ▼
Settings (pydantic-settings)
   ├── amap_api_key          → 高德地图 API Key
   ├── openai_api_key        → LLM API Key（可选，优先读环境变量 LLM_API_KEY）
   ├── openai_base_url       → LLM 基础 URL
   ├── openai_model          → LLM 模型名
   ├── unsplash_access_key   → Unsplash 访问密钥
   ├── cors_origins          → CORS 允许的前端地址
   ├── host / port           → 服务监听地址
   └── log_level             → 日志级别
```

MyLLM 会自动从环境变量 `LLM_API_KEY`、`LLM_BASE_URL`、`LLM_MODEL_ID` 读取配置，支持切换 OpenAI / Ollama / ModelScope 等后端。

---

## 九、启动方式

```bash
# 后端
cd backend
pip install -r requirements.txt
python run.py                    # uvicorn 启动, 默认 0.0.0.0:8000

# 前端
cd frontend
npm install
npm run dev                      # Vite 启动, 默认 localhost:5173
```

前端通过 `VITE_API_BASE_URL`（默认 `http://localhost:8000`）指向后端地址，CORS 已配置允许跨域。
