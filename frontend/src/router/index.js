import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '@/stores/user'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('@/views/Login.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/register',
    name: 'Register',
    component: () => import('@/views/Register.vue'),
    meta: { requiresAuth: false }
  },
  {
    path: '/',
    name: 'Home',
    component: () => import('@/views/Home.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/group-buy',
    name: 'GroupBuyList',
    component: () => import('@/views/group-buy/List.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/group-buy/create',
    name: 'CreateGroupBuy',
    component: () => import('@/views/group-buy/Create.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/group-buy/:id',
    name: 'GroupBuyDetail',
    component: () => import('@/views/group-buy/Detail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/expired-food',
    name: 'ExpiredFoodList',
    component: () => import('@/views/expired-food/List.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/expired-food/:id',
    name: 'ExpiredFoodDetail',
    component: () => import('@/views/expired-food/Detail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/orders',
    name: 'OrderList',
    component: () => import('@/views/orders/List.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/orders/:id',
    name: 'OrderDetail',
    component: () => import('@/views/orders/Detail.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/carbon',
    name: 'Carbon',
    component: () => import('@/views/Carbon.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/health',
    name: 'Health',
    component: () => import('@/views/health/Index.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/profile',
    name: 'Profile',
    component: () => import('@/views/user/Profile.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/points',
    name: 'Points',
    component: () => import('@/views/user/Points.vue'),
    meta: { requiresAuth: true }
  },
  {
    path: '/merchant/dashboard',
    name: 'MerchantDashboard',
    component: () => import('@/views/merchant/Dashboard.vue'),
    meta: { requiresAuth: true, role: 'merchant' }
  },
  {
    path: '/merchant/dishes',
    name: 'MerchantDishes',
    component: () => import('@/views/merchant/Dishes.vue'),
    meta: { requiresAuth: true, role: 'merchant' }
  },
  {
    path: '/merchant/expired-food',
    name: 'MerchantExpiredFood',
    component: () => import('@/views/merchant/ExpiredFood.vue'),
    meta: { requiresAuth: true, role: 'merchant' }
  },
  {
    path: '/leader/dashboard',
    name: 'LeaderDashboard',
    component: () => import('@/views/leader/Dashboard.vue'),
    meta: { requiresAuth: true, role: 'community_leader' }
  },
  {
    path: '/leader/orders',
    name: 'LeaderOrders',
    component: () => import('@/views/leader/Orders.vue'),
    meta: { requiresAuth: true, role: 'community_leader' }
  },
  {
    path: '/map',
    name: 'Map',
    component: () => import('@/views/Map.vue'),
    meta: { requiresAuth: true }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach(async (to, from, next) => {
  const userStore = useUserStore()
  const token = localStorage.getItem('access_token')

  if (to.meta.requiresAuth !== false && !token) {
    next('/login')
    return
  }

  if (to.meta.role) {
    if (!userStore.user) {
      await userStore.checkAuth()
    }
    
    if (userStore.user?.role !== to.meta.role) {
      next('/')
      return
    }
  }

  if ((to.path === '/login' || to.path === '/register') && token) {
    next('/')
    return
  }

  next()
})

export default router
