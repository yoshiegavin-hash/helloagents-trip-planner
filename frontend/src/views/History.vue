<template>
  <div class="history-container">
    <div class="page-header">
      <h1 class="page-title">📋 我的行程</h1>
      <div class="filter-bar">
        <a-select
          v-model:value="filterCity"
          placeholder="按城市筛选"
          allow-clear
          style="width: 180px"
          size="large"
        >
          <a-select-option v-for="city in uniqueCities" :key="city" :value="city">
            {{ city }}
          </a-select-option>
        </a-select>
        <a-switch v-model:checked="favoritesOnly" size="default" />
        <span class="switch-label">仅看收藏</span>
      </div>
    </div>

    <a-spin :spinning="loading">
      <a-empty v-if="!loading && filteredTrips.length === 0" description="暂无行程记录">
        <template #image>
          <div style="font-size: 64px;">🗺️</div>
        </template>
        <a-button type="primary" @click="goHome">去创建第一个行程</a-button>
      </a-empty>

      <a-list
        v-else
        :data-source="filteredTrips"
        :grid="{ gutter: 20, column: 3 }"
      >
        <template #renderItem="{ item }">
          <a-list-item>
            <a-card
              hoverable
              class="trip-card"
              :class="{ 'favorite-card': item.is_favorite }"
              @click="viewTrip(item)"
            >
              <template #cover>
                <div class="card-cover">
                  <span class="cover-icon">🗺️</span>
                  <span class="cover-city">{{ item.city }}</span>
                </div>
              </template>
              <template #title>
                <span class="card-title">{{ item.city }}{{ item.days }}日游</span>
              </template>
              <template #extra>
                <a-button
                  type="text"
                  size="small"
                  :style="{ color: item.is_favorite ? '#faad14' : '#d9d9d9', fontSize: '20px' }"
                  @click.stop="toggleFav(item)"
                >
                  {{ item.is_favorite ? '★' : '☆' }}
                </a-button>
              </template>
              <div class="card-info">
                <div class="info-row">
                  <span class="info-label">📅 生成时间</span>
                  <span class="info-value">{{ formatDate(item.created_at) }}</span>
                </div>
                <div class="info-row" v-if="item.budget">
                  <span class="info-label">💰 预算</span>
                  <span class="info-value">¥{{ item.budget }}</span>
                </div>
                <div class="info-row" v-if="item.feedback">
                  <span class="info-label">⭐ 评分</span>
                  <a-rate :value="item.feedback.rating" disabled allow-half size="small" />
                </div>
              </div>
              <template #actions>
                <a-button type="link" @click.stop="viewTrip(item)">
                  📄 查看详情
                </a-button>
                <a-button type="link" @click.stop="showFeedbackModal(item)">
                  ✍️ 评价
                </a-button>
              </template>
            </a-card>
          </a-list-item>
        </template>
      </a-list>
    </a-spin>

    <!-- 反馈弹窗 -->
    <a-modal
      v-model:open="feedbackModalVisible"
      title="提交行程反馈"
      ok-text="提交"
      cancel-text="取消"
      @ok="submitFeedback"
    >
      <a-form layout="vertical">
        <a-form-item label="评分">
          <a-rate v-model:value="feedbackForm.rating" allow-half />
        </a-form-item>
        <a-form-item label="评价（可选）">
          <a-textarea
            v-model:value="feedbackForm.comments"
            :rows="3"
            placeholder="说说这次行程体验如何..."
          />
        </a-form-item>
      </a-form>
    </a-modal>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import type { TripRecord } from '@/types'
import { getUserTrips, toggleFavoriteTrip, submitTripFeedback } from '@/services/memory'

const router = useRouter()
const loading = ref(false)
const trips = ref<TripRecord[]>([])
const filterCity = ref<string | undefined>(undefined)
const favoritesOnly = ref(false)

// 反馈弹窗
const feedbackModalVisible = ref(false)
const feedbackTargetTrip = ref<TripRecord | null>(null)
const feedbackForm = ref<{ rating: number; comments: string }>({
  rating: 0,
  comments: '',
})

// 去重城市列表
const uniqueCities = computed(() => {
  const cities = new Set(trips.value.map(t => t.city))
  return Array.from(cities)
})

// 过滤后的行程列表
const filteredTrips = computed(() => {
  let result = trips.value
  if (filterCity.value) {
    result = result.filter(t => t.city === filterCity.value)
  }
  if (favoritesOnly.value) {
    result = result.filter(t => t.is_favorite === 1)
  }
  return result
})

onMounted(async () => {
  await loadTrips()
})

async function loadTrips() {
  loading.value = true
  try {
    trips.value = await getUserTrips(50, false)
  } catch (e: any) {
    message.error(e.message || '加载行程列表失败')
  } finally {
    loading.value = false
  }
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
    hour: '2-digit', minute: '2-digit',
  })
}

function goHome() {
  router.push('/')
}

function viewTrip(trip: TripRecord) {
  // 将行程数据存入 sessionStorage，然后跳转到结果页
  sessionStorage.setItem('tripPlan', JSON.stringify(trip.plan_data))
  router.push('/result')
}

function toggleFav(trip: TripRecord) {
  toggleFavoriteTrip(trip.id)
    .then(res => {
      trip.is_favorite = res.is_favorite ? 1 : 0
      message.success(res.is_favorite ? '已收藏' : '已取消收藏')
    })
    .catch(() => {
      message.error('操作失败，请重试')
    })
}

function showFeedbackModal(trip: TripRecord) {
  feedbackTargetTrip.value = trip
  feedbackForm.value = { rating: trip.feedback?.rating ?? 0, comments: trip.feedback?.comments ?? '' }
  feedbackModalVisible.value = true
}

async function submitFeedback() {
  if (!feedbackTargetTrip.value) return
  if (feedbackForm.value.rating === 0) {
    message.warning('请先选择评分')
    return
  }
  try {
    await submitTripFeedback(feedbackTargetTrip.value.id, {
      rating: feedbackForm.value.rating,
      comments: feedbackForm.value.comments,
    })
    message.success('反馈提交成功，感谢你的评价！')
    feedbackModalVisible.value = false
    // 刷新列表
    await loadTrips()
  } catch (e: any) {
    message.error(e.message || '提交反馈失败')
  }
}
</script>

<style scoped>
.history-container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 40px 20px;
  min-height: 80vh;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 32px;
  flex-wrap: wrap;
  gap: 16px;
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  color: #333;
  margin: 0;
}

.filter-bar {
  display: flex;
  align-items: center;
  gap: 12px;
}

.switch-label {
  font-size: 14px;
  color: #666;
}

.trip-card {
  border-radius: 12px;
  transition: all 0.3s ease;
}

.trip-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
}

.favorite-card {
  border: 2px solid #faad14 !important;
}

.card-cover {
  height: 120px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: white;
}

.cover-icon {
  font-size: 36px;
  margin-bottom: 8px;
}

.cover-city {
  font-size: 20px;
  font-weight: 700;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
}

.card-info {
  padding: 4px 0;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  font-size: 13px;
}

.info-label {
  color: #999;
}

.info-value {
  color: #333;
  font-weight: 500;
}
</style>
