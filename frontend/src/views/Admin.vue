<template>
  <div class="admin-container">
    <div class="admin-header">
      <h1 class="page-title">📚 知识库管理</h1>
      <a-alert
        message="管理员功能"
        description="此页面用于管理 RAG 知识库，仅供管理员使用。"
        type="warning"
        show-icon
        class="admin-hint"
      />
    </div>

    <a-tabs v-model:activeKey="activeTab" type="card" size="large">
      <!-- ─── 统计面板 ─── -->
      <a-tab-pane key="stats" tab="📊 统计面板">
        <a-spin :spinning="statsLoading">
          <a-row :gutter="[24, 24]">
            <!-- 向量库统计 -->
            <a-col :span="12">
              <a-card title="🗄️ 向量库统计" :bordered="false" class="stat-card">
                <a-descriptions :column="1" bordered size="small" v-if="stats.vector_store">
                  <a-descriptions-item label="集合名称">
                    {{ stats.vector_store.name || '—' }}
                  </a-descriptions-item>
                  <a-descriptions-item label="向量数量">
                    <a-statistic :value="stats.vector_store.points_count || 0" />
                  </a-descriptions-item>
                  <a-descriptions-item label="索引向量数">
                    {{ stats.vector_store.indexed_vectors_count || 0 }}
                  </a-descriptions-item>
                  <a-descriptions-item label="分段数">
                    {{ stats.vector_store.segments_count || 0 }}
                  </a-descriptions-item>
                  <a-descriptions-item label="向量维度">
                    {{ stats.vector_store.config?.vector_size || '—' }}
                  </a-descriptions-item>
                  <a-descriptions-item label="距离算法">
                    {{ stats.vector_store.config?.distance || '—' }}
                  </a-descriptions-item>
                </a-descriptions>
              </a-card>
            </a-col>

            <!-- 本地文件统计 -->
            <a-col :span="12">
              <a-card title="📁 本地文件统计" :bordered="false" class="stat-card">
                <a-statistic
                  title="Markdown 文件总数"
                  :value="stats.local_files?.total || 0"
                  :suffix="'个'"
                />
                <a-divider />
                <h4>按分类分布</h4>
                <a-empty v-if="!stats.local_files?.by_category || Object.keys(stats.local_files.by_category).length === 0" description="暂无文件" />
                <a-tag v-for="(count, cat) in stats.local_files?.by_category" :key="cat" color="blue" style="margin: 4px">
                  {{ cat }} ({{ count }})
                </a-tag>
              </a-card>
            </a-col>
          </a-row>

          <!-- 本地文件列表 -->
          <a-card title="📄 文件列表" :bordered="false" style="margin-top: 24px">
            <a-table
              :columns="fileColumns"
              :data-source="stats.local_files?.files || []"
              :pagination="{ pageSize: 15 }"
              size="small"
              row-key="path"
            >
              <template #bodyCell="{ column, record }">
                <template v-if="column.dataIndex === 'name'">
                  <span class="file-name">📝 {{ record.name }}</span>
                </template>
              </template>
            </a-table>
          </a-card>

          <a-button type="primary" @click="loadStats" :loading="statsLoading" style="margin-top: 16px">
            🔄 刷新统计
          </a-button>
        </a-spin>
      </a-tab-pane>

      <!-- ─── 上传文件 ─── -->
      <a-tab-pane key="upload" tab="📤 上传文件">
        <a-row :gutter="24">
          <!-- 拖拽上传 -->
          <a-col :span="14">
            <a-card title="上传 Markdown 文件" :bordered="false">
              <a-upload-dragger
                :custom-request="handleFileUpload"
                :show-upload-list="false"
                :multiple="true"
                accept=".md,.txt"
              >
                <p class="ant-upload-drag-icon">📂</p>
                <p class="ant-upload-text">点击或拖拽文件到此区域</p>
                <p class="ant-upload-hint">支持 .md 和 .txt 文件，UTF-8 编码</p>
              </a-upload-dragger>

              <a-divider />

              <!-- 上传设置 -->
              <a-form layout="inline">
                <a-form-item label="城市">
                  <a-input v-model:value="uploadCity" placeholder="可选" style="width: 120px" />
                </a-form-item>
                <a-form-item label="分类">
                  <a-select v-model:value="uploadCategory" style="width: 120px">
                    <a-select-option value="guide">📖 攻略</a-select-option>
                    <a-select-option value="attraction">🎯 景点</a-select-option>
                    <a-select-option value="food">🍜 美食</a-select-option>
                    <a-select-option value="transport">🚇 交通</a-select-option>
                  </a-select>
                </a-form-item>
              </a-form>

              <!-- 上传历史 -->
              <a-divider />
              <h4>上传记录</h4>
              <a-empty v-if="uploadHistory.length === 0" description="还没有上传记录" />
              <a-timeline v-else>
                <a-timeline-item v-for="(item, i) in uploadHistory" :key="i" color="green">
                  <strong>{{ item.fileName }}</strong> — {{ item.message }}
                  <br />
                  <small style="color: #999">{{ item.time }}</small>
                </a-timeline-item>
              </a-timeline>
            </a-card>
          </a-col>

          <!-- 手动输入文本 -->
          <a-col :span="10">
            <a-card title="手动输入文本" :bordered="false">
              <a-form layout="vertical" @finish="submitText">
                <a-form-item label="文档ID（可选）">
                  <a-input v-model:value="textDocId" placeholder="留空自动生成" />
                </a-form-item>
                <a-form-item label="城市">
                  <a-input v-model:value="textCity" placeholder="例如: 北京" />
                </a-form-item>
                <a-form-item label="分类">
                  <a-select v-model:value="textCategory">
                    <a-select-option value="guide">📖 攻略</a-select-option>
                    <a-select-option value="attraction">🎯 景点</a-select-option>
                    <a-select-option value="food">🍜 美食</a-select-option>
                    <a-select-option value="transport">🚇 交通</a-select-option>
                  </a-select>
                </a-form-item>
                <a-form-item label="内容">
                  <a-textarea
                    v-model:value="textContent"
                    :rows="12"
                    placeholder="粘贴 Markdown 格式的攻略内容..."
                  />
                </a-form-item>
                <a-form-item>
                  <a-button type="primary" html-type="submit" :loading="textSubmitting" block>
                    📥 提交入库
                  </a-button>
                </a-form-item>
              </a-form>
            </a-card>
          </a-col>
        </a-row>
      </a-tab-pane>

      <!-- ─── 搜索预览 ─── -->
      <a-tab-pane key="search" tab="🔍 搜索预览">
        <a-card title="测试 RAG 检索效果" :bordered="false">
          <a-input-group compact style="margin-bottom: 24px">
            <a-select v-model:value="searchCategory" style="width: 120px">
              <a-select-option value="">全部分类</a-select-option>
              <a-select-option value="guide">攻略</a-select-option>
              <a-select-option value="attraction">景点</a-select-option>
              <a-select-option value="food">美食</a-select-option>
              <a-select-option value="transport">交通</a-select-option>
            </a-select>
            <a-input
              v-model:value="searchQuery"
              placeholder="输入搜索关键词，测试 RAG 检索效果..."
              style="width: calc(100% - 240px)"
              size="large"
              @pressEnter="doSearch"
            />
            <a-button type="primary" @click="doSearch" :loading="searchLoading" size="large">
              搜索
            </a-button>
          </a-input-group>

          <a-spin :spinning="searchLoading">
            <a-empty v-if="searchResults.length === 0 && !searchLoading" description="输入关键词后点击搜索" />

            <a-alert
              v-if="searchResults.length > 0"
              :message="`找到 ${searchResults.length} 条结果`"
              type="info"
              style="margin-bottom: 16px"
            />

            <a-list
              :data-source="searchResults"
              :grid="{ gutter: 16, column: 1 }"
            >
              <template #renderItem="{ item }">
                <a-list-item>
                  <a-card size="small" class="search-result-card">
                    <div class="result-header">
                      <span class="result-score">匹配度: {{ (item.score * 100).toFixed(1) }}%</span>
                      <a-tag v-if="item.city" color="blue">{{ item.city }}</a-tag>
                      <a-tag v-if="item.category">{{ getCategoryLabel(item.category) }}</a-tag>
                    </div>
                    <div class="result-content">{{ item.content }}</div>
                    <div class="result-source" v-if="item.source">
                      📁 {{ item.source }}
                    </div>
                  </a-card>
                </a-list-item>
              </template>
            </a-list>
          </a-spin>
        </a-card>
      </a-tab-pane>

      <!-- ─── 批量导入 ─── -->
      <a-tab-pane key="batch" tab="📦 批量导入">
        <a-card title="从本地目录批量导入" :bordered="false">
          <a-alert
            message="批量导入"
            description="将 backend/data/knowledge 目录下的所有 Markdown 文件批量导入到向量库。"
            type="info"
            show-icon
            style="margin-bottom: 24px"
          />
          <a-form layout="inline" style="margin-bottom: 16px">
            <a-form-item label="子目录">
              <a-input v-model:value="batchSubdir" placeholder="留空=根目录" style="width: 200px" />
            </a-form-item>
            <a-form-item>
              <a-button type="primary" @click="doBatchImport" :loading="batchImportLoading">
                📥 开始导入
              </a-button>
            </a-form-item>
          </a-form>
          <a-result
            v-if="batchResult"
            :status="batchResult.success ? 'success' : 'error'"
            :title="batchResult.message"
          >
            <template #extra>
              <a-tag v-for="f in batchResult.files" :key="f" style="margin: 4px">
                📝 {{ f }}
              </a-tag>
            </template>
          </a-result>
        </a-card>
      </a-tab-pane>
    </a-tabs>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { message } from 'ant-design-vue'
import type { ColumnsType } from 'ant-design-vue/es/table'
import apiClient from '@/services/api'

const API_PREFIX = '/api/admin/knowledge'

const activeTab = ref('stats')

// ─── 统计面板 ───────────────────────────
const statsLoading = ref(false)
const stats = ref<any>({
  vector_store: {},
  local_files: { total: 0, files: [], by_category: {} },
})

const fileColumns: ColumnsType<any> = [
  { title: '文件名', dataIndex: 'name', key: 'name', ellipsis: true },
  { title: '大小', dataIndex: 'size_kb', key: 'size_kb', width: 80 },
  { title: '修改时间', dataIndex: 'modified_at', key: 'modified_at', width: 180 },
]

// ─── 上传文件 ───────────────────────────
const uploadCity = ref('')
const uploadCategory = ref('guide')
const uploadHistory = ref<Array<{ fileName: string; message: string; time: string; chunks?: number }>>([])

// 手动输入
const textDocId = ref('')
const textCity = ref('')
const textCategory = ref('guide')
const textContent = ref('')
const textSubmitting = ref(false)

// ─── 搜索预览 ───────────────────────────
const searchQuery = ref('')
const searchCategory = ref('')
const searchLoading = ref(false)
const searchResults = ref<any[]>([])

// ─── 批量导入 ───────────────────────────
const batchSubdir = ref('')
const batchImportLoading = ref(false)
const batchResult = ref<any>(null)

// ─── 生命周期 ───────────────────────────
onMounted(async () => {
  await loadStats()
})

// ─── 统计加载 ───────────────────────────
async function loadStats() {
  statsLoading.value = true
  try {
    const { data } = await apiClient.get(`${API_PREFIX}/stats`)
    stats.value = data
  } catch (e: any) {
    message.error(e.message || '加载统计失败')
  } finally {
    statsLoading.value = false
  }
}

// ─── 文件上传 ───────────────────────────
async function handleFileUpload(options: any) {
  const { file } = options
  const formData = new FormData()
  formData.append('file', file)
  if (uploadCity.value) formData.append('city', uploadCity.value)
  formData.append('category', uploadCategory.value)

  try {
    const { data } = await apiClient.post(`${API_PREFIX}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    message.success(data.message)
    uploadHistory.value.unshift({
      fileName: data.file_name,
      message: `成功入库 ${data.chunks_count} 个分块`,
      time: new Date().toLocaleTimeString(),
      chunks: data.chunks_count,
    })
    await loadStats()
  } catch (e: any) {
    message.error(e.message || '上传失败')
    uploadHistory.value.unshift({
      fileName: file.name,
      message: `上传失败: ${e.message}`,
      time: new Date().toLocaleTimeString(),
    })
  }
}

// ─── 手动文本提交 ───────────────────────
async function submitText() {
  if (!textContent.value.trim()) {
    message.warning('请输入内容')
    return
  }
  textSubmitting.value = true
  const formData = new FormData()
  formData.append('content', textContent.value)
  if (textDocId.value) formData.append('doc_id', textDocId.value)
  if (textCity.value) formData.append('city', textCity.value)
  formData.append('category', textCategory.value)

  try {
    const { data } = await apiClient.post(`${API_PREFIX}/text`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    message.success(data.message)
    textContent.value = ''
    textDocId.value = ''
    textCity.value = ''
    await loadStats()
  } catch (e: any) {
    message.error(e.message || '提交失败')
  } finally {
    textSubmitting.value = false
  }
}

// ─── 搜索 ───────────────────────────────
async function doSearch() {
  if (!searchQuery.value.trim()) {
    message.warning('请输入搜索关键词')
    return
  }
  searchLoading.value = true
  searchResults.value = []
  try {
    const params: Record<string, string | number> = {
      q: searchQuery.value,
      top_k: 10,
    }
    if (searchCategory.value) params.category = searchCategory.value

    const { data } = await apiClient.get(`${API_PREFIX}/search`, { params })
    searchResults.value = data.results || []
    if (data.total === 0) {
      message.info('未找到相关内容')
    }
  } catch (e: any) {
    message.error(e.message || '搜索失败')
  } finally {
    searchLoading.value = false
  }
}

// ─── 批量导入 ───────────────────────────
async function doBatchImport() {
  batchImportLoading.value = true
  batchResult.value = null
  const formData = new FormData()
  if (batchSubdir.value) formData.append('dir_path', batchSubdir.value)

  try {
    const { data } = await apiClient.post(`${API_PREFIX}/batch-import`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    batchResult.value = data
    message.success(data.message)
    await loadStats()
  } catch (e: any) {
    message.error(e.message || '批量导入失败')
    batchResult.value = { success: false, message: e.message }
  } finally {
    batchImportLoading.value = false
  }
}

// ─── 工具函数 ───────────────────────────
function getCategoryLabel(cat: string): string {
  const labels: Record<string, string> = {
    guide: '📖 攻略',
    attraction: '🎯 景点',
    food: '🍜 美食',
    transport: '🚇 交通',
  }
  return labels[cat] || cat
}
</script>

<style scoped>
.admin-container {
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
  min-height: 80vh;
}

.admin-header {
  margin-bottom: 24px;
}

.page-title {
  font-size: 28px;
  font-weight: 700;
  color: #333;
  margin: 0 0 16px 0;
}

.admin-hint {
  border-radius: 12px;
}

.stat-card {
  border-radius: 12px;
}

.file-name {
  font-family: monospace;
  font-size: 13px;
}

/* 搜索结果卡片 */
.search-result-card {
  border-radius: 8px;
  transition: all 0.3s ease;
}

.search-result-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
}

.result-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
}

.result-score {
  font-weight: 700;
  color: #667eea;
  font-size: 14px;
}

.result-content {
  font-size: 14px;
  line-height: 1.8;
  color: #333;
  white-space: pre-wrap;
  word-break: break-word;
  max-height: 200px;
  overflow-y: auto;
  background: #f9f9f9;
  padding: 12px;
  border-radius: 6px;
}

.result-source {
  margin-top: 8px;
  font-size: 12px;
  color: #999;
}

/* 拖拽上传 */
:deep(.ant-upload-drag-icon) {
  font-size: 48px;
  margin-bottom: 8px;
}

:deep(.ant-upload-text) {
  font-size: 16px;
  color: #333;
}

:deep(.ant-upload-hint) {
  font-size: 13px;
  color: #999;
}
</style>
