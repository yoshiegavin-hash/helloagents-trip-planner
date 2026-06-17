// 类型定义

export interface Location {
  longitude: number
  latitude: number
}

export interface Attraction {
  name: string
  address: string
  location: Location
  visit_duration: number
  description: string
  category?: string
  rating?: number
  image_url?: string
  ticket_price?: number
}

export interface Meal {
  type: 'breakfast' | 'lunch' | 'dinner' | 'snack'
  name: string
  address?: string
  location?: Location
  description?: string
  estimated_cost?: number
}

export interface Hotel {
  name: string
  address: string
  location?: Location
  price_range: string
  rating: string
  distance: string
  type: string
  estimated_cost?: number
}

export interface Budget {
  total_attractions: number
  total_hotels: number
  total_meals: number
  total_transportation: number
  total: number
}

export interface DayPlan {
  date: string
  day_index: number
  description: string
  transportation: string
  accommodation: string
  hotel?: Hotel
  attractions: Attraction[]
  meals: Meal[]
}

export interface WeatherInfo {
  date: string
  day_weather: string
  night_weather: string
  day_temp: number
  night_temp: number
  wind_direction: string
  wind_power: string
}

export interface TripPlan {
  city: string
  start_date: string
  end_date: string
  days: DayPlan[]
  weather_info: WeatherInfo[]
  overall_suggestions: string
  budget?: Budget
}

export interface TripFormData {
  city: string
  start_date: string
  end_date: string
  travel_days: number
  transportation: string
  accommodation: string
  preferences: string[]
  free_text_input: string
  // 意图控制（用于聊天优化场景）
  intent_type?: 'new' | 'optimize' | 'qa'
  previous_plan?: TripPlan
}

// ─── 后端响应扩展 ───────────────────────────

export interface TripPlanResponse {
  success: boolean
  message: string
  data?: TripPlan
  trip_id?: number            // 新增：行程ID（用于反馈）
  context?: {                 // 新增：上下文信息
    used_memory: boolean
    rag_docs_count: number
    preferences_source: string
  }
}

// ─── 记忆系统类型 ───────────────────────────

export interface UserPreferences {
  pace: 'relaxed' | 'normal' | 'fast'
  budget_level: 'budget' | 'comfort' | 'luxury'
  interests: string[]
  avoid_types: string[]
  food_preference?: 'local' | 'chain' | 'fine_dining'
  transport_preference?: 'public' | 'taxi' | 'walk' | 'mix'
}

export interface UserProfile {
  id?: number
  user_id: string
  nickname?: string
  preferences: UserPreferences
  visited_cities: string[]
  created_at?: string
  updated_at?: string
}

export interface TripRecord {
  id: number
  user_id?: string
  session_id?: string
  city: string
  days: number
  budget?: number
  plan_data: TripPlan
  feedback?: { rating: number; comments?: string }
  is_favorite: number   // 0 或 1
  created_at: string
}

export interface FavoriteItem {
  id: number
  user_id?: string
  item_type: 'attraction' | 'restaurant' | 'hotel' | 'trip'
  item_id: string
  item_data?: Record<string, unknown>
  notes?: string
  created_at: string
}

export interface ChatMessage {
  id?: number
  session_id?: string
  user_id?: string
  role: 'user' | 'assistant' | 'system'
  content: string
  metadata?: Record<string, unknown>
  created_at: string
}
