<template>
  <div id="app">
    <a-layout style="min-height: 100vh">
      <a-layout-header class="app-header">
        <div class="header-left">
          <router-link to="/" class="logo">
            🌍 HelloAgents智能旅行助手
          </router-link>
        </div>
        <div class="header-nav">
          <a-button
            v-for="item in navItems"
            :key="item.path"
            :type="currentRoute === item.path ? 'primary' : 'link'"
            class="nav-btn"
            @click="router.push(item.path)"
          >
            {{ item.label }}
          </a-button>
        </div>
      </a-layout-header>
      <a-layout-content style="padding: 24px">
        <router-view :key="currentRoute" />
      </a-layout-content>
      <a-layout-footer style="text-align: center">
        HelloAgents智能旅行助手 ©2025 基于HelloAgents框架
      </a-layout-footer>
    </a-layout>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'

const route = useRoute()
const router = useRouter()
const currentRoute = computed(() => route.path)

const navItems = [
  { path: '/', label: '🏠 首页' },
  { path: '/history', label: '📋 我的行程' },
  { path: '/favorites', label: '⭐ 我的收藏' },
  { path: '/settings', label: '⚙️ 偏好设置' },
  { path: '/admin', label: '📚 知识库管理' },
]
</script>

<style scoped>
.app-header {
  background: #001529;
  padding: 0 50px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-left {
  display: flex;
  align-items: center;
}

.logo {
  color: white;
  font-size: 20px;
  font-weight: bold;
  text-decoration: none;
  white-space: nowrap;
  margin-right: 24px;
}

.logo:hover {
  color: #1890ff;
}

.header-nav {
  display: flex;
  gap: 4px;
}

.nav-btn {
  color: rgba(255, 255, 255, 0.85) !important;
  background: transparent !important;
  border: none !important;
  font-size: 15px;
  height: auto;
  padding: 8px 16px;
}

.nav-btn:hover {
  color: #fff !important;
  background: rgba(255, 255, 255, 0.1) !important;
}

:deep(.nav-btn.ant-btn-primary) {
  color: #fff !important;
  background: #1890ff !important;
}
</style>

<style>
#app {
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial,
    'Noto Sans', sans-serif;
}
</style>
