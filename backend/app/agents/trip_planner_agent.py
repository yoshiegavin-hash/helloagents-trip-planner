"""多智能体旅行规划系统"""

import json
import concurrent.futures
from typing import Dict, Any, List, Tuple, Optional
from hello_agents.agents.simple_agent import MySimpleAgent
from hello_agents.tools.buildtin.persistent_mcp import PersistentMCPTool
from ..services.llm_service import get_llm
from ..models.schemas import TripRequest, TripPlan, DayPlan, Attraction, Meal, WeatherInfo, Location, Hotel
from ..config import get_settings

# ============ Agent提示词 ============

ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

**重要提示:**
你必须使用工具来搜索景点!不要自己编造景点信息!

**工具调用格式:**
使用maps_text_search工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=景点关键词,city=城市名]`

**示例:**
用户: "搜索北京的历史文化景点"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=历史文化,city=北京]

用户: "搜索上海的公园"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=公园,city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 参数用逗号分隔
"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

**重要提示:**
你必须使用工具来查询天气!不要自己编造天气信息!

**工具调用格式:**
使用maps_weather工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_weather:city=城市名]`

**示例:**
用户: "查询北京天气"
你的回复: [TOOL_CALL:amap_maps_weather:city=北京]

用户: "上海的天气怎么样"
你的回复: [TOOL_CALL:amap_maps_weather:city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

**重要提示:**
你必须使用工具来搜索酒店!不要自己编造酒店信息!

**工具调用格式:**
使用maps_text_search工具搜索酒店时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=酒店,city=城市名]`

**示例:**
用户: "搜索北京的酒店"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=酒店,city=北京]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 关键词使用"酒店"或"宾馆"
"""

PLANNER_AGENT_PROMPT = """你是行程规划专家。你的任务是根据景点信息和天气信息,生成详细的旅行计划。

请严格按照以下JSON格式返回旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [
        {
          "name": "景点名称",
          "address": "详细地址",
          "location": {"longitude": 116.397128, "latitude": 39.916527},
          "visit_duration": 120,
          "description": "景点详细描述",
          "category": "景点类别",
          "ticket_price": 60
        }
      ],
      "meals": [
        {"type": "breakfast", "name": "早餐推荐", "description": "早餐描述", "estimated_cost": 30},
        {"type": "lunch", "name": "午餐推荐", "description": "午餐描述", "estimated_cost": 50},
        {"type": "dinner", "name": "晚餐推荐", "description": "晚餐描述", "estimated_cost": 80}
      ]
    }
  ],
  "weather_info": [
    {
      "date": "YYYY-MM-DD",
      "day_weather": "晴",
      "night_weather": "多云",
      "day_temp": 25,
      "night_temp": 15,
      "wind_direction": "南风",
      "wind_power": "1-3级"
    }
  ],
  "overall_suggestions": "总体建议",
  "budget": {
    "total_attractions": 180,
    "total_hotels": 1200,
    "total_meals": 480,
    "total_transportation": 200,
    "total": 2060
  }
}
```

**重要提示:**
1. weather_info数组必须包含每一天的天气信息
2. 温度必须是纯数字(不要带°C等单位)
3. 每天安排2-3个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 提供实用的旅行建议
7. **必须包含预算信息**:
   - 景点门票价格(ticket_price)
   - 餐饮预估费用(estimated_cost)
   - 酒店预估费用(estimated_cost)
   - 预算汇总(budget)包含各项总费用
"""

QA_AGENT_PROMPT = """你是旅行助手。用户正在查看一份已有的行程，现在向你提问或要求总结。

**你的任务:**
- 根据用户的问题和提供的"当前行程"信息，用自然语言回答
- 可以做对比总结（旧行程 vs 新行程）、费用总结、景点总结等
- **不要输出 JSON**，直接用自然语言回答
- 回答要简洁、有条理，使用 Markdown 格式

**回答规则:**
1. 如果用户问"之前的XX是什么"，从"当前行程"中提取信息回答
2. 如果用户要求对比，先列出旧的，再列出新的，最后总结差异
3. 如果用户问费用，从行程的 hotel.estimated_cost、attraction.ticket_price、meal.estimated_cost 中提取汇总
4. 如果用户的请求实际上是要修改行程（如"换一个更便宜的酒店"），请返回 JSON 格式的新行程（与 PLANNER_AGENT_PROMPT 相同的 JSON 格式）
5. 只在确实需要重新规划时才输出 JSON，否则用自然语言回答
"""


class MultiAgentTripPlanner:
    """多智能体旅行规划系统"""

    def __init__(self):
        """初始化多智能体系统"""
        print("🔄 开始初始化多智能体旅行规划系统...")

        try:
            settings = get_settings()
            self.llm = get_llm()

            # 创建共享的MCP工具(只创建一次，使用持久化连接)
            print("  - 创建共享MCP工具...")
            self.amap_tool = PersistentMCPTool(
                name="amap",
                description="高德地图服务,包含景点搜索、天气查询、路线规划等工具",
                server_command=["uvx", "amap-mcp-server"],
                env={"AMAP_MAPS_API_KEY": settings.amap_api_key},
                auto_expand=True
            )
            self.amap_tool.expandable=True

            # 创建景点搜索Agent
            print("  - 创建景点搜索Agent...")
            self.attraction_agent = MySimpleAgent(
                name="景点搜索专家",
                llm=self.llm,
                system_prompt=ATTRACTION_AGENT_PROMPT
            )
            self.attraction_agent.add_tool(self.amap_tool)

            # 创建天气查询Agent
            print("  - 创建天气查询Agent...")
            self.weather_agent = MySimpleAgent(
                name="天气查询专家",
                llm=self.llm,
                system_prompt=WEATHER_AGENT_PROMPT
            )
            self.weather_agent.add_tool(self.amap_tool)

            # 创建酒店推荐Agent
            print("  - 创建酒店推荐Agent...")
            self.hotel_agent = MySimpleAgent(
                name="酒店推荐专家",
                llm=self.llm,
                system_prompt=HOTEL_AGENT_PROMPT
            )
            self.hotel_agent.add_tool(self.amap_tool)

            # 创建行程规划Agent(不需要工具)
            print("  - 创建行程规划Agent...")
            self.planner_agent = MySimpleAgent(
                name="行程规划专家",
                llm=self.llm,
                system_prompt=PLANNER_AGENT_PROMPT
            )

            print(f"✅ 多智能体系统初始化成功")
            print(f"   景点搜索Agent: {len(self.attraction_agent.list_tools())} 个工具")
            print(f"   天气查询Agent: {len(self.weather_agent.list_tools())} 个工具")
            print(f"   酒店推荐Agent: {len(self.hotel_agent.list_tools())} 个工具")

        except Exception as e:
            print(f"❌ 多智能体系统初始化失败: {str(e)}")
            import traceback
            traceback.print_exc()
            raise
    
    def plan_trip(self, request: TripRequest) -> Tuple[TripPlan, Optional[str]]:
        """
        使用多智能体协作生成旅行计划

        Args:
            request: 旅行请求

        Returns:
            (旅行计划, 问答文本) — qa 意图时返回 answer，其余返回 None
        """
        # qa 意图：直接用 QA prompt 回答用户问题，不重新规划
        if request.intent_type == "qa" and request.previous_plan:
            return self._answer_question(request)

        try:
            print(f"\n{'='*60}")
            intent_label = {"new": "🆕 全新规划", "optimize": "🔄 优化行程"}.get(request.intent_type, "🚀 多智能体规划")
            print(f"{intent_label}")
            print(f"目的地: {request.city}")
            print(f"日期: {request.start_date} 至 {request.end_date}")
            print(f"天数: {request.travel_days}天")
            print(f"偏好: {', '.join(request.preferences) if request.preferences else '无'}")
            if request.previous_plan:
                print(f"📋 附带旧行程上下文（{len(request.previous_plan.days)} 天）")
            print(f"{'='*60}\n")

            # 步骤0: RAG 检索攻略知识
            print("📚 步骤0: RAG 检索攻略知识...")
            rag_context = self._get_rag_context(request)
            if rag_context:
                print(f"  检索到 {len(rag_context)} 字攻略知识")
            else:
                print("  未检索到相关攻略，将仅使用实时数据")

            # 步骤1-3: 并行执行景点搜索、天气查询、酒店搜索
            print("📡 并行执行: 景点搜索 + 天气查询 + 酒店搜索...\n")
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:
                attraction_future = executor.submit(self._search_attractions, request)
                weather_future = executor.submit(self._search_weather, request)
                hotel_future = executor.submit(self._search_hotels, request)

                # 等待所有任务完成
                concurrent.futures.wait([attraction_future, weather_future, hotel_future])

                attraction_response = attraction_future.result()
                weather_response = weather_future.result()
                hotel_response = hotel_future.result()

            print(f"景点搜索结果: {attraction_response[:200]}...\n")
            print(f"天气查询结果: {weather_response[:200]}...\n")
            print(f"酒店搜索结果: {hotel_response[:200]}...\n")

            # 步骤4: 行程规划Agent整合信息生成计划
            print("📋 步骤4: 生成行程计划...")
            planner_query = self._build_planner_query(request, attraction_response, weather_response, hotel_response, rag_context)
            planner_response = self.planner_agent.run(planner_query)
            print(f"行程规划结果: {planner_response[:300]}...\n")

            # 解析最终计划
            trip_plan = self._parse_response(planner_response, request)

            print(f"{'='*60}")
            print(f"✅ 旅行计划生成完成!")
            print(f"{'='*60}\n")

            return trip_plan, None

        except Exception as e:
            print(f"❌ 生成旅行计划失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._create_fallback_plan(request), None

    def _answer_question(self, request: TripRequest) -> Tuple[TripPlan, str]:
        """
        qa 意图：根据旧行程上下文回答用户问题

        Returns:
            (旧行程数据, 问答文本)
        """
        prev = request.previous_plan
        user_q = request.free_text_input or ""

        print(f"\n{'='*60}")
        print(f"💬 QA 模式：回答用户问题")
        print(f"问题: {user_q}")
        print(f"{'='*60}\n")

        # 构建旧行程摘要作为上下文
        prev_summary = self._summarize_plan(prev)

        qa_query = f"""用户正在查看一份行程，现在提出以下问题。请根据"当前行程"信息回答。

**当前行程摘要:**
{prev_summary}

**用户问题:** {user_q}

请用自然语言回答，不要输出 JSON。如果问题涉及修改行程（如"换一个更便宜的酒店"），可以返回 JSON 格式的新行程。"""

        # 使用 QA prompt
        self.planner_agent.system_prompt = QA_AGENT_PROMPT
        answer = self.planner_agent.run(qa_query)
        # 恢复原 prompt
        self.planner_agent.system_prompt = PLANNER_AGENT_PROMPT

        # 检查回答是否包含 JSON（说明用户其实在要求重新规划）
        if "```json" in answer or (answer.strip().startswith("{") and "days" in answer):
            # 用户其实在要求重新规划，解析 JSON 返回新行程
            try:
                new_plan = self._parse_response(answer, request)
                return new_plan, None
            except Exception:
                pass

        # 返回旧行程 + 问答文本
        return prev, answer

    def _summarize_plan(self, plan: "TripPlan") -> str:
        """将 TripPlan 对象转为易读的文本摘要，供 LLM 参考"""
        parts = [f"城市: {plan.city}", f"日期: {plan.start_date} 至 {plan.end_date}"]
        for d in plan.days:
            parts.append(f"\n第{d.day_index+1}天 ({d.date}):")
            if d.hotel:
                parts.append(f"  酒店: {d.hotel.name} | 价位: {d.hotel.price_range} | 预估: {d.hotel.estimated_cost}元")
            if d.attractions:
                for a in d.attractions:
                    parts.append(f"  景点: {a.name} | 门票: {a.ticket_price}元 | {a.description[:50]}")
            if d.meals:
                for m in d.meals:
                    parts.append(f"  餐饮: {m.type} - {m.name} | 预估: {m.estimated_cost}元")
        if plan.budget:
            b = plan.budget
            parts.append(f"\n预算汇总: 景点{b.total_attractions}元 + 酒店{b.total_hotels}元 + 餐饮{b.total_meals}元 + 交通{b.total_transportation}元 = 总计{b.total}元")
        return "\n".join(parts)

    def _get_rag_context(self, request: TripRequest) -> Optional[str]:
        """RAG 检索相关攻略知识

        Args:
            request: 旅行请求

        Returns:
            攻略知识文本，如果 RAG 不可用则返回 None
        """
        try:
            from ..hello_agents.memory.rag.pipeline import (
                create_rag_pipeline,
                load_and_chunk_texts,
                index_chunks,
                search_vectors,
            )
            import os
            from pathlib import Path

            # 创建 RAG 管道
            pipeline = create_rag_pipeline(
                qdrant_url=None,
                qdrant_api_key=None,
                collection_name="trip_planner_knowledge",
                rag_namespace="travel",
            )

            # 自动加载知识库目录（如果尚未加载）
            knowledge_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
                "data", "knowledge", "guides"
            )
            stats = pipeline["get_stats"]()
            if stats.get("points_count", 0) == 0 and os.path.exists(knowledge_dir):
                print(f"  知识库为空，自动加载: {knowledge_dir}")
                files = list(Path(knowledge_dir).glob("**/*.md"))
                if files:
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
                    print(f"  已加载 {len(file_paths)} 个文件, {len(chunks)} 个分块")

            # 检索相关攻略
            query = f"{request.city} {request.travel_days}天旅游攻略"
            if request.preferences:
                query += " " + " ".join(request.preferences[:2])

            results = search_vectors(
                store=pipeline["store"],
                query=query,
                top_k=3,
                rag_namespace=pipeline["namespace"],
            )

            if not results:
                return None

            # 合并为上下文文本
            parts = []
            for i, r in enumerate(results, 1):
                meta = r.get("metadata", {})
                content = meta.get("content", "").strip()
                source = os.path.basename(meta.get("source_path", ""))
                if content:
                    parts.append(f"[攻略{i}] 来源: {source}\n{content}")

            return "\n\n".join(parts) if parts else None

        except Exception as e:
            print(f"  RAG 检索失败: {e}")
            return None

    def _search_attractions(self, request: TripRequest) -> str:
        """搜索景点"""
        query = self._build_attraction_query(request)
        return self.attraction_agent.run(query)

    def _search_weather(self, request: TripRequest) -> str:
        """查询天气"""
        return self.weather_agent.run(f"请查询{request.city}的天气信息")

    def _search_hotels(self, request: TripRequest) -> str:
        """搜索酒店"""
        return self.hotel_agent.run(f"请搜索{request.city}的{request.accommodation}酒店")

    def _build_attraction_query(self, request: TripRequest) -> str:
        """构建景点搜索查询 - 直接包含工具调用"""
        keywords = []
        if request.preferences:
            # 只取第一个偏好作为关键词
            keywords = request.preferences[0]
        else:
            keywords = "景点"

        # 直接返回工具调用格式
        query = f"请使用amap_maps_text_search工具搜索{request.city}的{keywords}相关景点。\n[TOOL_CALL:amap_maps_text_search:keywords={keywords},city={request.city}]"
        return query

    def _build_planner_query(self, request: TripRequest, attractions: str, weather: str, hotels: str = "", rag_context: Optional[str] = None) -> str:
        """构建行程规划查询"""
        # RAG 攻略知识部分
        rag_section = ""
        if rag_context:
            rag_section = f"""**攻略知识 (来自知识库):**
{rag_context}

**提示:** 请优先参考以上攻略中的路线和建议，结合实时数据生成行程。

"""

        # 旧行程上下文（用于 optimize 意图）
        prev_section = ""
        if request.previous_plan:
            prev = request.previous_plan
            hotel_names = [d.hotel.name if d.hotel else "无" for d in prev.days]
            attraction_names = [a.name for d in prev.days for a in d.attractions]
            prev_section = f"""**当前行程（用户正在查看的旧版本）:**
- 酒店: {', '.join(dict.fromkeys(hotel_names))}
- 景点: {', '.join(dict.fromkeys(attraction_names)[:15])}
- 总体建议: {prev.overall_suggestions[:200]}

**注意:** 用户可能要求修改其中某些部分。请在满足用户额外要求的前提下，尽量保留旧行程中合理的部分。

"""

        query = f"""请根据以下信息生成{request.city}的{request.travel_days}天旅行计划:

**基本信息:**
- 城市: {request.city}
- 日期: {request.start_date} 至 {request.end_date}
- 天数: {request.travel_days}天
- 交通方式: {request.transportation}
- 住宿: {request.accommodation}
- 偏好: {', '.join(request.preferences) if request.preferences else '无'}

{rag_section}{prev_section}**景点信息:**
{attractions}

**天气信息:**
{weather}

**酒店信息:**
{hotels}

**要求:**
1. 每天安排2-3个景点
2. 每天必须包含早中晚三餐
3. 每天推荐一个具体的酒店(从酒店信息中选择)
4. 考虑景点之间的距离和交通方式
5. 返回完整的JSON格式数据
6. 景点的经纬度坐标要真实准确
"""
        if request.free_text_input:
            query += f"\n**额外要求:** {request.free_text_input}"

        return query
    
    def _parse_response(self, response: str, request: TripRequest) -> TripPlan:
        """
        解析Agent响应
        
        Args:
            response: Agent响应文本
            request: 原始请求
            
        Returns:
            旅行计划
        """
        try:
            # 尝试从响应中提取JSON
            # 查找JSON代码块
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "{" in response and "}" in response:
                # 直接查找JSON对象
                json_start = response.find("{")
                json_end = response.rfind("}") + 1
                json_str = response[json_start:json_end]
            else:
                raise ValueError("响应中未找到JSON数据")
            
            # 解析JSON
            data = json.loads(json_str)
            
            # 转换为TripPlan对象
            trip_plan = TripPlan(**data)
            
            return trip_plan
            
        except Exception as e:
            print(f"⚠️  解析响应失败: {str(e)}")
            print(f"   将使用备用方案生成计划")
            return self._create_fallback_plan(request)
    
    def _create_fallback_plan(self, request: TripRequest) -> TripPlan:
        """创建备用计划(当Agent失败时)"""
        from datetime import datetime, timedelta
        
        # 解析日期
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        
        # 创建每日行程
        days = []
        for i in range(request.travel_days):
            current_date = start_date + timedelta(days=i)
            
            day_plan = DayPlan(
                date=current_date.strftime("%Y-%m-%d"),
                day_index=i,
                description=f"第{i+1}天行程",
                transportation=request.transportation,
                accommodation=request.accommodation,
                attractions=[
                    Attraction(
                        name=f"{request.city}景点{j+1}",
                        address=f"{request.city}市",
                        location=Location(longitude=116.4 + i*0.01 + j*0.005, latitude=39.9 + i*0.01 + j*0.005),
                        visit_duration=120,
                        description=f"这是{request.city}的著名景点",
                        category="景点"
                    )
                    for j in range(2)
                ],
                meals=[
                    Meal(type="breakfast", name=f"第{i+1}天早餐", description="当地特色早餐"),
                    Meal(type="lunch", name=f"第{i+1}天午餐", description="午餐推荐"),
                    Meal(type="dinner", name=f"第{i+1}天晚餐", description="晚餐推荐")
                ]
            )
            days.append(day_plan)
        
        return TripPlan(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            days=days,
            weather_info=[],
            overall_suggestions=f"这是为您规划的{request.city}{request.travel_days}日游行程,建议提前查看各景点的开放时间。"
        )


# 全局多智能体系统实例
_multi_agent_planner = None


def get_trip_planner_agent() -> MultiAgentTripPlanner:
    """获取多智能体旅行规划系统实例(单例模式)"""
    global _multi_agent_planner

    if _multi_agent_planner is None:
        _multi_agent_planner = MultiAgentTripPlanner()

    return _multi_agent_planner

