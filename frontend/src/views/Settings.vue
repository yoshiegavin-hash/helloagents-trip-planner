<template>
  <div class="settings-container">
    <h1 class="page-title">⚙️ 偏好设置</h1>
    <p class="page-desc">
      设置你的旅行偏好，系统会在规划行程时自动参考这些偏好，为你生成更个性化的行程。
    </p>

    <a-spin :spinning="loading">
      <!-- 个人资料 -->
      <a-card title="👤 个人资料" :bordered="false" class="settings-card">
        <a-form layout="vertical" @finish="saveSettings">
          <a-form-item label="昵称">
            <a-input
              v-model:value="form.nickname"
              placeholder="给自己取个昵称"
              size="large"
              style="max-width: 400px"
            />
          </a-form-item>
          <a-form-item>
            <a-button type="primary" size="large" @click="saveSettings">
              💾 保存资料
            </a-button>
          </a-form-item>
        </a-form>
      </a-card>

      <!-- 旅行偏好 -->
      <a-card title="🧭 旅行偏好" :bordered="false" class="settings-card">
        <a-form layout="vertical">
          <!-- 旅行节奏 -->
          <a-form-item label="旅行节奏">
            <a-radio-group v-model:value="form.preferences.pace">
              <a-radio-button value="relaxed">🐢 休闲</a-radio-button>
              <a-radio-button value="normal">🚶 正常</a-radio-button>
              <a-radio-button value="fast">🏃 紧凑</a-radio-button>
            </a-radio-group>
          </a-form-item>

          <!-- 预算档位 -->
          <a-form-item label="预算档位">
            <a-radio-group v-model:value="form.preferences.budget_level">
              <a-radio-button value="budget">💰 经济</a-radio-button>
              <a-radio-button value="comfort">🏨 舒适</a-radio-button>
              <a-radio-button value="luxury">⭐ 豪华</a-radio-button>
            </a-radio-group>
          </a-form-item>

          <!-- 兴趣标签 -->
          <a-form-item label="兴趣标签">
            <a-checkbox-group v-model:value="form.preferences.interests">
              <div class="checkbox-grid">
                <a-checkbox value="历史文化">🏛️ 历史文化</a-checkbox>
                <a-checkbox value="自然风光">🏞️ 自然风光</a-checkbox>
                <a-checkbox value="美食">🍜 美食</a-checkbox>
                <a-checkbox value="购物">🛍️ 购物</a-checkbox>
                <a-checkbox value="艺术">🎨 艺术</a-checkbox>
                <a-checkbox value="休闲">☕ 休闲</a-checkbox>
                <a-checkbox value="冒险">🧗 冒险</a-checkbox>
                <a-checkbox value="亲子">👨‍👩‍👧 亲子</a-checkbox>
              </div>
            </a-checkbox-group>
          </a-form-item>

          <!-- 不喜欢的类型 -->
          <a-form-item label="不喜欢的类型">
            <a-checkbox-group v-model:value="form.preferences.avoid_types">
              <div class="checkbox-grid">
                <a-checkbox value="shopping">🛍️ 购物团</a-checkbox>
                <a-checkbox value="crowded">👥 人多的景点</a-checkbox>
                <a-checkbox value="hiking">🥾 爬山徒步</a-checkbox>
                <a-checkbox value="nightlife">🌙 夜生活</a-checkbox>
                <a-checkbox value="theme_park">🎢 主题乐园</a-checkbox>
              </div>
            </a-checkbox-group>
          </a-form-item>

          <!-- 餐饮偏好 -->
          <a-form-item label="餐饮偏好">
            <a-radio-group v-model:value="form.preferences.food_preference">
              <a-radio value="local">🍜 当地特色</a-radio>
              <a-radio value="chain">🍔 连锁快餐</a-radio>
              <a-radio value="fine_dining">🍷 精致餐饮</a-radio>
            </a-radio-group>
          </a-form-item>

          <!-- 交通偏好 -->
          <a-form-item label="交通偏好">
            <a-radio-group v-model:value="form.preferences.transport_preference">
              <a-radio value="public">🚇 公共交通</a-radio>
              <a-radio value="taxi">🚕 打车/网约车</a-radio>
              <a-radio value="walk">🚶 步行</a-radio>
              <a-radio value="mix">🔀 混合</a-radio>
            </a-radio-group>
          </a-form-item>

          <a-form-item>
            <a-button type="primary" size="large" @click="savePreferences">
              💾 保存偏好
            </a-button>
            <a-button style="margin-left: 12px" size="large" @click="resetPreferences">
              🔄 恢复默认
            </a-button>
          </a-form-item>
        </a-form>
      </a-card>

      <!-- 已访问城市 -->
      <a-card title="🌍 已访问城市" :bordered="false" class="settings-card">
        <a-empty v-if="!profile?.visited_cities?.length" description="暂无访问记录" />
        <a-space v-else wrap>
          <a-tag
            v-for="city in profile.visited_cities"
            :key="city"
            closable
            @close="removeCity(city)"
            color="blue"
          >
            {{ city }}
          </a-tag>
        </a-space>
        <p class="hint-text">
          系统会根据你的历史行程自动标记已访问城市，避免重复推荐相同景点。
        </p>
      </a-card>

      <!-- 数据管理 -->
      <a-card title="🗄️ 数据管理" :bordered="false" class="settings-card">
        <a-space direction="vertical" style="width: 100%">
          <a-alert
            message="本地用户数据"
            description="当前使用本地用户标识，数据仅存储在你的浏览器中。关闭浏览器或清除缓存会丢失用户标识，但不影响服务端行程记录。"
            type="info"
            show-icon
          />
          <a-space>
            <a-popconfirm
              title="确定要清空所有对话历史吗？"
              ok-text="确定"
              cancel-text="取消"
              @confirm="clearConversation"
            >
              <a-button danger>🗑️ 清空对话历史</a-button>
            </a-popconfirm>
          </a-space>
        </a-space>
      </a-card>
    </a-spin>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import type { UserProfile, UserPreferences } from '@/types'
import {
  getUserProfile,
  updateUserProfile,
  updatePreferences,
} from '@/services/memory'

const loading = ref(false)
const profile = ref<UserProfile | null>(null)

const DEFAULT_PREFS: UserPreferences = {
  pace: 'normal',
  budget_level: 'comfort',
  interests: [],
  avoid_types: [],
  food_preference: 'local',
  transport_preference: 'public',
}

const form = ref<{
  nickname: string
  preferences: UserPreferences
}>({
  nickname: '',
  preferences: { ...DEFAULT_PREFS },
})

onMounted(async () => {
  await loadProfile()
})

async function loadProfile() {
  loading.value = true
  try {
    profile.value = await getUserProfile()
    if (profile.value) {
      form.value.nickname = profile.value.nickname || ''
      // 合并服务端偏好和默认值
      form.value.preferences = {
        ...DEFAULT_PREFS,
        ...profile.value.preferences,
      }
    }
  } catch (e: any) {
    message.error(e.message || '加载用户资料失败')
  } finally {
    loading.value = false
  }
}

async function saveSettings() {
  try {
    await updateUserProfile(form.value.nickname || undefined, form.value.preferences)
    message.success('个人资料已保存')
    await loadProfile()
  } catch (e: any) {
    message.error(e.message || '保存资料失败')
  }
}

async function savePreferences() {
  try {
    await updatePreferences(form.value.preferences)
    message.success('偏好设置已保存')
    await loadProfile()
  } catch (e: any) {
    message.error(e.message || '保存偏好失败')
  }
}

function resetPreferences() {
  form.value.preferences = { ...DEFAULT_PREFS }
  message.info('已恢复默认偏好')
}

async function removeCity(city: string) {
  // 前端仅更新本地显示，城市移除需通过后端 API（如果后端支持）
  if (profile.value) {
    profile.value.visited_cities = profile.value.visited_cities.filter(c => c !== city)
    message.info(`已移除城市：${city}`)
  }
}

async function clearConversation() {
  try {
    const sessionId = sessionStorage.getItem('sessionId')
    if (!sessionId) {
      message.info('没有可清空的对话历史')
      return
    }
    // 调用后端清空接口（需要后端实现）
    const { default: apiClient } = await import('@/services/api')
    await apiClient.delete(`/api/memory/conversation/${sessionId}`)
    message.success('对话历史已清空')
  } catch (e: any) {
    message.error(e.message || '清空对话失败')
  }
}
</script>

<style scoped>
.settings-container {
  max-width: 800px;
  margin: 0 auto;
  padding: 40px 20px;
  min-height: 80vh;
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  color: #333;
  margin: 0 0 8px 0;
}

.page-desc {
  color: #666;
  font-size: 14px;
  margin: 0 0 32px 0;
  line-height: 1.6;
}

.settings-card {
  margin-bottom: 24px;
  border-radius: 12px;
}

.checkbox-grid {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.checkbox-grid :deep(.ant-checkbox-wrapper) {
  margin: 0;
}

.hint-text {
  font-size: 12px;
  color: #999;
  margin-top: 12px;
}
</style>
