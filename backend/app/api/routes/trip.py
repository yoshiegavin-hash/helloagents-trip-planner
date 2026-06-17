"""旅行规划API路由"""

import asyncio
import uuid
from concurrent.futures import ThreadPoolExecutor
from fastapi import APIRouter, HTTPException
from ...models.schemas import (
    TripRequest,
    TripPlanResponse,
    ErrorResponse
)
from ...agents.trip_planner_agent import get_trip_planner_agent

router = APIRouter(prefix="/trip", tags=["旅行规划"])

# 线程池用于执行阻塞的 Agent 调用
# max_workers 需 ≥ 并行 Agent 数量（景点/天气/酒店 = 3），避免排队等待
executor = ThreadPoolExecutor(max_workers=4)


@router.post(
    "/plan",
    response_model=TripPlanResponse,
    summary="生成旅行计划",
    description="根据用户输入的旅行需求,生成详细的旅行计划"
)
async def plan_trip(request: TripRequest):
    """
    生成旅行计划

    Args:
        request: 旅行请求参数

    Returns:
        旅行计划响应（可能包含 answer 字段用于 qa 意图）
    """
    try:
        intent = request.intent_type or "new"
        print(f"\n{'='*60}")
        print(f"📥 收到旅行规划请求 (意图: {intent}):")
        print(f"   城市: {request.city}")
        print(f"   日期: {request.start_date} - {request.end_date}")
        print(f"   天数: {request.travel_days}")
        if request.previous_plan:
            print(f"   旧行程: {len(request.previous_plan.days)} 天")
        print(f"{'='*60}\n")

        # 在线程池中执行阻塞的 Agent 调用
        loop = asyncio.get_event_loop()
        trip_plan, answer = await loop.run_in_executor(executor, _run_plan_trip, request)

        # 生成唯一 trip_id
        trip_id = str(uuid.uuid4())[:12]

        if answer:
            # qa 意图：返回问答文本，保留旧行程数据
            print(f"💬 QA 回答生成完成\n")
            return TripPlanResponse(
                success=True,
                message="问答完成",
                data=trip_plan,
                trip_id=trip_id,
                answer=answer
            )

        print("✅ 旅行计划生成成功,准备返回响应\n")

        return TripPlanResponse(
            success=True,
            message="旅行计划生成成功",
            data=trip_plan,
            trip_id=trip_id
        )

    except HTTPException:
        raise
    except Exception as e:
        print(f"❌ 生成旅行计划失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"生成旅行计划失败: {str(e)}"
        )


def _run_plan_trip(request: TripRequest):
    """在线程池中执行旅行规划（阻塞调用）"""
    # 获取Agent实例
    print("🔄 获取多智能体系统实例...")
    agent = get_trip_planner_agent()

    # 生成旅行计划
    print("🚀 开始生成旅行计划...")
    return agent.plan_trip(request)


@router.get(
    "/health",
    summary="健康检查",
    description="检查旅行规划服务是否正常"
)
async def health_check():
    """健康检查"""
    try:
        # 检查Agent是否可用
        agent = get_trip_planner_agent()
        
        return {
            "status": "healthy",
            "service": "trip-planner",
            "agent_name": agent.agent.name,
            "tools_count": len(agent.agent.list_tools())
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"服务不可用: {str(e)}"
        )

