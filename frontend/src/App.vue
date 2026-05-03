<template>
  <el-config-provider :locale="zhCn">
    <div id="app">
      <el-container class="main-container">
        <el-header v-if="isLoggedIn" class="app-header">
          <div class="header-content">
            <div class="logo">
              <el-icon size="28" color="#67c23a"><ShoppingCart /></el-icon>
              <span class="logo-text">社区拼鲜</span>
            </div>
            <el-menu
              :default-active="activeMenu"
              mode="horizontal"
              background-color="transparent"
              text-color="#333"
              active-text-color="#67c23a"
              router
            >
              <el-menu-item index="/">
                <el-icon><HomeFilled /></el-icon>
                <span>首页</span>
              </el-menu-item>
              <el-menu-item index="/group-buy">
                <el-icon><User /></el-icon>
                <span>社区拼单</span>
              </el-menu-item>
              <el-menu-item index="/expired-food">
                <el-icon><Food /></el-icon>
                <span>临期食援</span>
              </el-menu-item>
              <el-menu-item index="/orders">
                <el-icon><Document /></el-icon>
                <span>我的订单</span>
              </el-menu-item>
              <el-menu-item index="/carbon">
                <el-icon><Connection /></el-icon>
                <span>碳减排</span>
              </el-menu-item>
              <el-menu-item index="/health">
                <el-icon><FirstAidKit /></el-icon>
                <span>健康管理</span>
              </el-menu-item>
            </el-menu>
            <div class="user-info">
              <el-dropdown @command="handleCommand">
                <span class="user-dropdown">
                  <el-avatar :size="32" :src="userStore.user?.avatar">
                    <el-icon><User /></el-icon>
                  </el-avatar>
                  <span class="username">{{ userStore.user?.nickname || '用户' }}</span>
                  <el-icon><ArrowDown /></el-icon>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item command="profile">
                      <el-icon><User /></el-icon>
                      个人中心
                    </el-dropdown-item>
                    <el-dropdown-item command="points">
                      <el-icon><Coin /></el-icon>
                      我的积分
                    </el-dropdown-item>
                    <el-dropdown-item v-if="userStore.user?.role === 'merchant'" command="merchant">
                      <el-icon><OfficeBuilding /></el-icon>
                      商家中心
                    </el-dropdown-item>
                    <el-dropdown-item v-if="userStore.user?.role === 'community_leader'" command="leader">
                      <el-icon><OfficeBuilding /></el-icon>
                      团长中心
                    </el-dropdown-item>
                    <el-dropdown-item divided command="logout">
                      <el-icon><SwitchButton /></el-icon>
                      退出登录
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </div>
        </el-header>
        <el-main class="app-main">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </div>
  </el-config-provider>
</template>

<script setup>
import { computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores/user'
import zhCn from 'element-plus/es/locale/lang/zh-cn'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()

const isLoggedIn = computed(() => userStore.isLoggedIn)
const activeMenu = computed(() => route.path)

const handleCommand = (command) => {
  switch (command) {
    case 'profile':
      router.push('/profile')
      break
    case 'points':
      router.push('/points')
      break
    case 'merchant':
      router.push('/merchant/dashboard')
      break
    case 'leader':
      router.push('/leader/dashboard')
      break
    case 'logout':
      userStore.logout()
      router.push('/login')
      break
  }
}

onMounted(() => {
  const token = localStorage.getItem('access_token')
  if (token) {
    userStore.checkAuth()
  }
})
</script>

<style lang="scss">
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: 'PingFang SC', 'Microsoft YaHei', sans-serif;
  background-color: #f5f7fa;
}

.main-container {
  height: 100%;
}

.app-header {
  background-color: #fff;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  padding: 0;

  .header-content {
    max-width: 1400px;
    margin: 0 auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    height: 100%;

    .logo {
      display: flex;
      align-items: center;
      gap: 8px;

      .logo-text {
        font-size: 20px;
        font-weight: bold;
        color: #67c23a;
      }
    }

    .el-menu {
      border: none;
      flex: 1;
      justify-content: center;

      .el-menu-item {
        font-size: 15px;
      }
    }

    .user-info {
      .user-dropdown {
        display: flex;
        align-items: center;
        gap: 8px;
        cursor: pointer;

        .username {
          font-size: 14px;
          color: #333;
        }
      }
    }
  }
}

.app-main {
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
  width: 100%;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.page-container {
  background-color: #fff;
  border-radius: 8px;
  padding: 24px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
}

.page-title {
  font-size: 20px;
  font-weight: bold;
  color: #303133;
  margin-bottom: 20px;
  padding-bottom: 16px;
  border-bottom: 1px solid #ebeef5;
}

.card-hover {
  transition: all 0.3s ease;
  cursor: pointer;

  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 16px rgba(0, 0, 0, 0.1);
  }
}

.status-tag {
  padding: 4px 12px;
  border-radius: 4px;
  font-size: 12px;

  &.pending {
    background-color: #ecf5ff;
    color: #409eff;
  }

  &.confirmed {
    background-color: #f0f9eb;
    color: #67c23a;
  }

  &.cancelled {
    background-color: #fdf6ec;
    color: #e6a23c;
  }

  &.paid {
    background-color: #e1f3d8;
    color: #67c23a;
  }

  &.available {
    background-color: #f4f4f5;
    color: #909399;
  }

  &.in_delivery {
    background-color: #ecf5ff;
    color: #409eff;
  }

  &.completed {
    background-color: #f0f9eb;
    color: #67c23a;
  }
}
</style>
