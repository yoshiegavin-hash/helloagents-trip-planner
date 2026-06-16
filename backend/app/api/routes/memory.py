"""记忆管理 API 路由"""

from fastapi import APIRouter, HTTPException, Query, Header
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import sqlite3
import os
import json
from datetime import datetime, timezone

router = APIRouter(prefix="/memory", tags=["记忆管理"])

# ─── 数据库初始化 ─────────────────────────────────

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "memory.db")
os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def get_db():
    """获取数据库连接"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """初始化数据库表"""
    conn = get_db()
    cursor = conn.cursor()

    # 用户画像表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_profiles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT UNIQUE NOT NULL,
            nickname TEXT,
            preferences TEXT,
            visited_cities TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 行程记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS trip_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            session_id TEXT,
            city TEXT NOT NULL,
            days INTEGER NOT NULL,
            budget REAL,
            plan_data TEXT,
            user_feedback TEXT,
            is_favorite INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 对话历史表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS conversation_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            user_id TEXT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            metadata TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 收藏表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_favorites (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id TEXT NOT NULL,
            item_type TEXT NOT NULL,
            item_id TEXT NOT NULL,
            item_data TEXT,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # 创建索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_trips_user ON trip_records(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_conv_session ON conversation_history(session_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_fav_user ON user_favorites(user_id)")

    conn.commit()
    conn.close()


# 启动时初始化
init_db()


# ─── 请求/响应模型 ───────────────────────────────

class UpdateProfileRequest(BaseModel):
    nickname: Optional[str] = None
    preferences: Optional[Dict[str, Any]] = None
    visited_cities: Optional[List[str]] = None


class PreferencesUpdate(BaseModel):
    preferences: Dict[str, Any]


class TripFeedbackRequest(BaseModel):
    rating: Optional[int] = None
    comments: Optional[str] = None
    feedback: Optional[Dict[str, Any]] = None


class FavoriteRequest(BaseModel):
    item_type: str
    item_id: str
    item_data: Optional[Dict[str, Any]] = None
    notes: Optional[str] = None


class AddMessageRequest(BaseModel):
    session_id: str
    role: str
    content: str
    user_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


# ─── API 端点 ────────────────────────────────────

@router.get("/profile", summary="获取用户画像")
async def get_user_profile(x_user_id: str = Header(..., description="用户ID")):
    """获取用户画像"""
    try:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM user_profiles WHERE user_id = ?", (x_user_id,))
        row = cursor.fetchone()
        conn.close()

        if not row:
            return {
                "success": True,
                "user_id": x_user_id,
                "profile": None
            }

        return {
            "success": True,
            "user_id": x_user_id,
            "profile": {
                "nickname": row["nickname"],
                "preferences": json.loads(row["preferences"]) if row["preferences"] else {},
                "visited_cities": json.loads(row["visited_cities"]) if row["visited_cities"] else [],
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取画像失败: {str(e)}")


@router.post("/profile", summary="创建/更新用户画像")
async def update_user_profile(
    request: UpdateProfileRequest,
    x_user_id: str = Header(..., description="用户ID")
):
    """创建或更新用户画像"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        # 检查是否存在
        cursor.execute("SELECT id FROM user_profiles WHERE user_id = ?", (x_user_id,))
        exists = cursor.fetchone()

        if exists:
            cursor.execute("""
                UPDATE user_profiles
                SET nickname = COALESCE(?, nickname),
                    preferences = COALESCE(?, preferences),
                    visited_cities = COALESCE(?, visited_cities),
                    updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (
                request.nickname,
                json.dumps(request.preferences) if request.preferences else None,
                json.dumps(request.visited_cities) if request.visited_cities else None,
                x_user_id
            ))
        else:
            cursor.execute("""
                INSERT INTO user_profiles (user_id, nickname, preferences, visited_cities)
                VALUES (?, ?, ?, ?)
            """, (
                x_user_id,
                request.nickname,
                json.dumps(request.preferences) if request.preferences else "{}",
                json.dumps(request.visited_cities or [])
            ))

        conn.commit()
        conn.close()

        return {"success": True, "message": "用户画像已更新"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新画像失败: {str(e)}")


@router.patch("/preferences", summary="更新偏好")
async def update_preferences(
    request: PreferencesUpdate,
    x_user_id: str = Header(..., description="用户ID")
):
    """合并式更新用户偏好"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        # 获取现有偏好
        cursor.execute("SELECT preferences FROM user_profiles WHERE user_id = ?", (x_user_id,))
        row = cursor.fetchone()

        existing = json.loads(row["preferences"]) if row and row["preferences"] else {}
        existing.update(request.preferences)

        if row:
            cursor.execute("""
                UPDATE user_profiles
                SET preferences = ?, updated_at = CURRENT_TIMESTAMP
                WHERE user_id = ?
            """, (json.dumps(existing), x_user_id))
        else:
            cursor.execute("""
                INSERT INTO user_profiles (user_id, preferences)
                VALUES (?, ?)
            """, (x_user_id, json.dumps(existing)))

        conn.commit()
        conn.close()

        return {"success": True, "message": "偏好已更新"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"更新偏好失败: {str(e)}")


@router.get("/trips", summary="获取历史行程")
async def get_user_trips(
    x_user_id: str = Header(..., description="用户ID"),
    limit: int = Query(20, description="返回数量"),
    favorites_only: bool = Query(False, description="仅获取收藏的行程")
):
    """获取用户历史行程"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        query = "SELECT * FROM trip_records WHERE user_id = ?"
        params = [x_user_id]

        if favorites_only:
            query += " AND is_favorite = 1"

        query += " ORDER BY created_at DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        trips = []
        for row in rows:
            trips.append({
                "id": row["id"],
                "city": row["city"],
                "days": row["days"],
                "budget": row["budget"],
                "plan_data": json.loads(row["plan_data"]) if row["plan_data"] else None,
                "user_feedback": json.loads(row["user_feedback"]) if row["user_feedback"] else None,
                "is_favorite": bool(row["is_favorite"]),
                "created_at": row["created_at"],
            })

        return {
            "success": True,
            "trips": trips,
            "total": len(trips)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取行程失败: {str(e)}")


@router.post("/trips/{trip_id}/feedback", summary="提交行程反馈")
async def submit_trip_feedback(
    trip_id: int,
    request: TripFeedbackRequest,
):
    """提交行程反馈"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT user_feedback FROM trip_records WHERE id = ?", (trip_id,))
        row = cursor.fetchone()

        existing = json.loads(row["user_feedback"]) if row and row["user_feedback"] else {}
        if request.rating is not None:
            existing["rating"] = request.rating
        if request.comments is not None:
            existing["comments"] = request.comments
        if request.feedback:
            existing.update(request.feedback)

        cursor.execute("""
            UPDATE trip_records
            SET user_feedback = ?
            WHERE id = ?
        """, (json.dumps(existing), trip_id))
        conn.commit()
        conn.close()

        return {"success": True, "message": "反馈已提交"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交反馈失败: {str(e)}")


@router.post("/trips/{trip_id}/favorite", summary="切换行程收藏状态")
async def toggle_favorite(trip_id: int):
    """切换行程收藏状态"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("SELECT is_favorite FROM trip_records WHERE id = ?", (trip_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            raise HTTPException(status_code=404, detail="行程不存在")

        new_val = 1 - row["is_favorite"]
        cursor.execute("UPDATE trip_records SET is_favorite = ? WHERE id = ?", (new_val, trip_id))
        conn.commit()
        conn.close()

        return {"success": True, "is_favorite": bool(new_val)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"切换收藏失败: {str(e)}")


@router.get("/favorites", summary="获取收藏列表")
async def get_favorites(
    x_user_id: str = Header(..., description="用户ID"),
    item_type: Optional[str] = Query(None, description="过滤类型")
):
    """获取用户收藏"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        query = "SELECT * FROM user_favorites WHERE user_id = ?"
        params = [x_user_id]

        if item_type:
            query += " AND item_type = ?"
            params.append(item_type)

        query += " ORDER BY created_at DESC"

        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()

        favs = []
        for row in rows:
            favs.append({
                "id": row["id"],
                "item_type": row["item_type"],
                "item_id": row["item_id"],
                "item_data": json.loads(row["item_data"]) if row["item_data"] else None,
                "notes": row["notes"],
                "created_at": row["created_at"],
            })

        return {"success": True, "favorites": favs, "total": len(favs)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取收藏失败: {str(e)}")


@router.post("/favorites", summary="添加收藏")
async def add_favorite(
    request: FavoriteRequest,
    x_user_id: str = Header(..., description="用户ID")
):
    """添加收藏"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO user_favorites (user_id, item_type, item_id, item_data, notes)
            VALUES (?, ?, ?, ?, ?)
        """, (
            x_user_id,
            request.item_type,
            request.item_id,
            json.dumps(request.item_data) if request.item_data else None,
            request.notes
        ))
        conn.commit()
        fav_id = cursor.lastrowid
        conn.close()

        return {"success": True, "id": fav_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加收藏失败: {str(e)}")


@router.delete("/favorites/{fav_id}", summary="取消收藏")
async def remove_favorite(fav_id: int, x_user_id: str = Header(..., description="用户ID")):
    """取消收藏"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM user_favorites WHERE id = ? AND user_id = ?", (fav_id, x_user_id))
        deleted = cursor.rowcount
        conn.commit()
        conn.close()

        return {"success": True, "deleted": deleted > 0}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"取消收藏失败: {str(e)}")


@router.get("/conversation/{session_id}", summary="获取对话历史")
async def get_conversation(
    session_id: str,
    limit: int = Query(20, description="返回数量")
):
    """获取对话历史"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM conversation_history
            WHERE session_id = ?
            ORDER BY created_at ASC
            LIMIT ?
        """, (session_id, limit))
        rows = cursor.fetchall()
        conn.close()

        messages = []
        for row in rows:
            messages.append({
                "role": row["role"],
                "content": row["content"],
                "metadata": json.loads(row["metadata"]) if row["metadata"] else {},
                "created_at": row["created_at"],
            })

        return {"success": True, "messages": messages, "total": len(messages)}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取对话失败: {str(e)}")


@router.post("/conversation", summary="添加对话消息")
async def add_conversation_message(request: AddMessageRequest):
    """添加对话消息"""
    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO conversation_history (session_id, user_id, role, content, metadata)
            VALUES (?, ?, ?, ?, ?)
        """, (
            request.session_id,
            request.user_id,
            request.role,
            request.content,
            json.dumps(request.metadata) if request.metadata else None
        ))
        conn.commit()
        msg_id = cursor.lastrowid
        conn.close()

        return {"success": True, "id": msg_id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加消息失败: {str(e)}")
