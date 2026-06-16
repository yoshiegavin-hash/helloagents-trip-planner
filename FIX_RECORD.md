# helloagents-trip-planner 项目修复记录

> 生成时间：2026-06-16
> 用途：将本文档带入新对话，可快速了解项目状态和已修复的问题

---

## 项目概览

- **项目路径**：`D:\AI_Project\helloagents-trip-planner`
- **技术栈**：FastAPI（后端）+ Vue3/Vite（前端）+ HelloAgents 框架 + 高德地图 MCP
- **依赖的本地源码**：
  - `D:\AI_code\hello-agents` — HelloAgents 框架源码
  - `D:\AI_code\Base-Agent` — Base-Agent 源码

## 已修复的 Bug

### 1. CORS 跨域问题
- **现象**：前端 OPTIONS 预检请求返回 400
- **原因**：前端因 5173 端口被占用跑在 5174，但后端 CORS 白名单只有 5173
- **修复**：`backend/.env` 中 `CORS_ORIGINS` 添加 `http://localhost:5174`

### 2. MCP 工具发现阻塞（hello-agents 核心 bug）
- **文件**：`D:\AI_code\hello-agents\src\hello_agents\tools\buildtin\protocol_tools.py` 的 `_discover_tools()` 方法
- **3 个子 bug**：
  1. **缺少 `notifications/initialized`**：MCP 协议要求 initialize 后必须发送 initialized 通知，否则服务器不处理后续请求
  2. **Windows GBK 编码崩溃**：`text=True` 在 Windows 上用 GBK 解码 stdout，MCP 服务器返回 UTF-8 中文时 `UnicodeDecodeError`
  3. **`proc.stdout.read()` 无限阻塞**：`amap-mcp-server` 是持久进程不会退出 EOF，`read()` 永远等不到结束
- **修复要点**：
  - 改用**二进制模式**读取 stdout + UTF-8 解码
  - 改为**逐行读取** + 匹配 JSON-RPC response id
  - 发送 `notifications/initialized` 通知
  - 用后台线程 drain stderr 防止缓冲区满死锁

### 3. LLM 调用链过长
- **现象**：7 次串行 LLM 调用，总耗时 200-300 秒
- **修复**：`trip_planner_agent.py` 中步骤 1-3（景点/天气/酒店）改为 `ThreadPoolExecutor` **并行执行**
- **效果**：从串行改为 `max(景点,天气,酒店) + 规划` 两阶段，实际耗时降至 ~136 秒

### 4. 其他修复
- 前端超时从 120s 增加到 300s（`frontend/src/services/api.ts`）
- 后端 LLM 超时从 60s 增加到 300s（`backend/.env`）
- 后端使用 `python -m uvicorn` 不带 reload 启动（避免 reload 模式下路由注册问题）
- `trip.py` 使用 `asyncio.run_in_executor` 避免阻塞 FastAPI 事件循环

## 当前运行状态

| 服务 | 地址 | 状态 |
|------|------|------|
| 后端 | http://localhost:8000 | ✅ 运行中 |
| 前端 | http://localhost:5174 | ✅ 运行中 |
| API 文档 | http://localhost:8000/docs | ✅ 可访问 |

### 启动命令
```bash
# 后端
cd D:\AI_Project\helloagents-trip-planner\backend
venv\Scripts\activate
python -m uvicorn app.api.main:app --host 0.0.0.0 --port 8000

# 前端（另一个终端）
cd D:\AI_Project\helloagents-trip-planner\frontend
npm run dev
```

## 项目架构

### 多 Agent 协作流程
```
用户请求 → 并行执行 ─┬─ 景点搜索Agent → LLM → MCP工具(高德搜索) → LLM整合
                     ├─ 天气查询Agent → LLM → MCP工具(天气查询) → LLM整合
                     └─ 酒店搜索Agent → LLM → MCP工具(酒店搜索) → LLM整合
         ↓
    行程规划Agent → LLM整合所有信息 → JSON旅行计划
```

### 核心文件
- `backend/app/api/routes/trip.py` — 旅行规划 API 路由
- `backend/app/agents/trip_planner_agent.py` — 多 Agent 编排（含并行优化）
- `backend/app/api/main.py` — FastAPI 主应用 + CORS 配置
- `backend/app/config.py` — 配置管理 + sys.path 注入本地源码
- `backend/app/models/schemas.py` — Pydantic 数据模型

## 待优化方向（未实现）

1. **减少 LLM 调用次数**：当前 7 次（并行后仍有 4+ 次），可考虑直接调用高德 HTTP API 代替 Agent+MCP，只保留 1 次 LLM 做规划
2. **流式响应**：前端逐步显示进度，改善用户体验
3. **MCP 工具复用**：当前每个 Agent 初始化时都重复注册 17 个工具，可共享实例

## 关键配置

```env
# backend/.env
LLM_API_KEY=sk-3fa76cd2970a488c885dc889e35860c8
LLM_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL_ID=qwen3.6-plus
LLM_TIMEOUT=300
AMAP_API_KEY=5784fffa8e2ebebc45c5e13f48e8a396
CORS_ORIGINS=http://localhost:5173,http://localhost:3000,http://localhost:5174
```
