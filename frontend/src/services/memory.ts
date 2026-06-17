/**
 * 记忆系统 API 服务
 * 对应后端 /api/memory/* 接口
 */

import apiClient from './api'
import type { UserProfile, UserPreferences, TripRecord, FavoriteItem, ChatMessage } from '@/types'

// ─── 用户画像 ───────────────────────────────

/** 获取当前用户画像 */
export async function getUserProfile(): Promise<UserProfile | null> {
  try {
    const { data } = await apiClient.get<UserProfile>('/api/memory/profile')
    return data
  } catch {
    return null
  }
}

/** 创建或更新用户画像 */
export async function updateUserProfile(
  nickname?: string,
  preferences?: Partial<UserPreferences>
): Promise<UserProfile> {
  const { data } = await apiClient.post<UserProfile>('/api/memory/profile', {
    nickname,
    preferences,
  })
  return data
}

/** 增量更新用户偏好（合并式） */
export async function updatePreferences(
  prefs: Partial<UserPreferences>
): Promise<{ ok: boolean }> {
  const { data } = await apiClient.patch<{ ok: boolean }>('/api/memory/preferences', prefs)
  return data
}

// ─── 行程记录 ───────────────────────────────

/** 获取用户历史行程列表 */
export async function getUserTrips(
  limit = 20,
  favoritesOnly = false
): Promise<TripRecord[]> {
  const { data } = await apiClient.get<TripRecord[]>('/api/memory/trips', {
    params: { limit, favorites: favoritesOnly },
  })
  return data
}

/** 提交行程反馈（评分 + 评论） */
export async function submitTripFeedback(
  tripId: number,
  feedback: { rating: number; comments?: string }
): Promise<{ ok: boolean }> {
  const { data } = await apiClient.post<{ ok: boolean }>(
    `/api/memory/trips/${tripId}/feedback`,
    feedback
  )
  return data
}

/** 切换行程收藏状态 */
export async function toggleFavoriteTrip(
  tripId: number
): Promise<{ is_favorite: boolean }> {
  const { data } = await apiClient.post<{ is_favorite: boolean }>(
    `/api/memory/trips/${tripId}/favorite`
  )
  return data
}

// ─── 收藏管理 ───────────────────────────────

/** 获取收藏列表 */
export async function getFavorites(itemType?: string): Promise<FavoriteItem[]> {
  const { data } = await apiClient.get<FavoriteItem[]>('/api/memory/favorites', {
    params: { type: itemType },
  })
  return data
}

/** 添加收藏 */
export async function addFavorite(
  itemType: string,
  itemId: string,
  itemData?: Record<string, unknown>,
  notes?: string
): Promise<{ id: number }> {
  const { data } = await apiClient.post<{ id: number }>('/api/memory/favorites', {
    item_type: itemType,
    item_id: itemId,
    item_data: itemData,
    notes,
  })
  return data
}

/** 取消收藏 */
export async function removeFavorite(favId: number): Promise<{ ok: boolean }> {
  const { data } = await apiClient.delete<{ ok: boolean }>(
    `/api/memory/favorites/${favId}`
  )
  return data
}

// ─── 对话历史 ───────────────────────────────

/** 获取指定会话的对话历史 */
export async function getConversation(
  sessionId: string,
  limit = 20
): Promise<ChatMessage[]> {
  const { data } = await apiClient.get<ChatMessage[]>(
    `/api/memory/conversation/${sessionId}`,
    { params: { limit } }
  )
  return data
}
