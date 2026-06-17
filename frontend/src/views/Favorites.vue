<template>
  <div class="favorites-container">
    <div class="page-header">
      <h1 class="page-title">⭐ 我的收藏</h1>
      <a-select
        v-model:value="filterType"
        placeholder="按类型筛选"
        allow-clear
        style="width: 180px"
        size="large"
      >
        <a-select-option value="attraction">🎯 景点</a-select-option>
        <a-select-option value="restaurant">🍽️ 餐厅</a-select-option>
        <a-select-option value="hotel">🏨 酒店</a-select-option>
        <a-select-option value="trip">🗺️ 行程</a-select-option>
      </a-select>
    </div>

    <a-spin :spinning="loading">
      <a-empty v-if="!loading && favorites.length === 0" description="还没有收藏">
        <template #image>
          <div style="font-size: 64px;">⭐</div>
        </template>
        <a-button type="primary" @click="goHome">去探索行程</a-button>
      </a-empty>

      <a-list
        v-else
        :data-source="favorites"
        :grid="{ gutter: 20, column: 3 }"
      >
        <template #renderItem="{ item }">
          <a-list-item>
            <a-card hoverable class="favorite-card">
              <template #title>
                <div class="card-header">
                  <span class="type-badge">{{ getTypeIcon(item.item_type) }}</span>
                  <span class="item-name">{{ getItemName(item) }}</span>
                </div>
              </template>
              <template #extra>
                <a-popconfirm
                  title="确定取消收藏？"
                  ok-text="确定"
                  cancel-text="取消"
                  @confirm="removeFav(item.id)"
                >
                  <a-button type="text" danger size="small">
                    🗑️
                  </a-button>
                </a-popconfirm>
              </template>
              <div class="card-body">
                <p v-if="item.notes" class="note-text">
                  📝 {{ item.notes }}
                </p>
                <p class="meta-text">
                  收藏于 {{ formatDate(item.created_at) }}
                </p>
                <!-- 景点详情 -->
                <div v-if="item.item_type === 'attraction' && item.item_data" class="detail-list">
                  <p v-if="item.item_data.description">
                    {{ item.item_data.description }}
                  </p>
                  <p v-if="item.item_data.address">📍 {{ item.item_data.address }}</p>
                  <p v-if="item.item_data.ticket_price">🎫 ¥{{ item.item_data.ticket_price }}</p>
                  <p v-if="item.item_data.rating">⭐ {{ item.item_data.rating }}</p>
                </div>
                <!-- 酒店详情 -->
                <div v-if="item.item_type === 'hotel' && item.item_data" class="detail-list">
                  <p v-if="item.item_data.address">📍 {{ item.item_data.address }}</p>
                  <p v-if="item.item_data.price_range">💰 {{ item.item_data.price_range }}</p>
                  <p v-if="item.item_data.rating">⭐ {{ item.item_data.rating }}</p>
                </div>
                <!-- 行程概览 -->
                <div v-if="item.item_type === 'trip' && item.item_data" class="detail-list">
                  <p>🗺️ {{ item.item_data.city }}{{ item.item_data.days }}日游</p>
                  <p v-if="item.item_data.budget">💰 预算 ¥{{ item.item_data.budget }}</p>
                </div>
              </div>
            </a-card>
          </a-list-item>
        </template>
      </a-list>
    </a-spin>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { message } from 'ant-design-vue'
import type { FavoriteItem } from '@/types'
import { getFavorites, removeFavorite } from '@/services/memory'

const router = useRouter()
const loading = ref(false)
const favorites = ref<FavoriteItem[]>([])
const filterType = ref<string | undefined>(undefined)

onMounted(async () => {
  await loadFavorites()
})

watch(filterType, () => {
  loadFavorites()
})

async function loadFavorites() {
  loading.value = true
  try {
    favorites.value = await getFavorites(filterType.value)
  } catch (e: any) {
    message.error(e.message || '加载收藏列表失败')
  } finally {
    loading.value = false
  }
}

function getTypeIcon(type: string): string {
  const icons: Record<string, string> = {
    attraction: '🎯',
    restaurant: '🍽️',
    hotel: '🏨',
    trip: '🗺️',
  }
  return icons[type] || '⭐'
}

function getItemName(item: FavoriteItem): string {
  if (item.item_data?.name) return item.item_data.name
  if (item.item_data?.city) return `${item.item_data.city}${item.item_data.days || ''}日游`
  return item.item_id
}

function formatDate(dateStr: string): string {
  const d = new Date(dateStr)
  return d.toLocaleDateString('zh-CN', {
    year: 'numeric', month: '2-digit', day: '2-digit',
  })
}

function goHome() {
  router.push('/')
}

async function removeFav(favId: number) {
  try {
    await removeFavorite(favId)
    message.success('已取消收藏')
    await loadFavorites()
  } catch (e: any) {
    message.error(e.message || '取消收藏失败')
  }
}
</script>

<style scoped>
.favorites-container {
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
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  color: #333;
  margin: 0;
}

.favorite-card {
  border-radius: 12px;
  transition: all 0.3s ease;
}

.favorite-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 8px 24px rgba(102, 126, 234, 0.15);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 8px;
}

.type-badge {
  font-size: 18px;
}

.item-name {
  font-weight: 600;
  font-size: 15px;
}

.card-body {
  font-size: 13px;
  color: #666;
}

.note-text {
  background: #fff7e6;
  padding: 8px 12px;
  border-radius: 6px;
  margin: 8px 0;
}

.meta-text {
  color: #999;
  font-size: 12px;
}

.detail-list p {
  margin: 4px 0;
  line-height: 1.6;
}
</style>
