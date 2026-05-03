import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import authApi from '@/api/auth'
import userApi from '@/api/user'

export const useUserStore = defineStore('user', () => {
  const user = ref(null)
  const token = ref(localStorage.getItem('access_token') || '')
  const refreshToken = ref(localStorage.getItem('refresh_token') || '')

  const isLoggedIn = computed(() => !!token.value && !!user.value)
  const isMerchant = computed(() => user.value?.role === 'merchant')
  const isCommunityLeader = computed(() => user.value?.role === 'community_leader')
  const isVolunteer = computed(() => user.value?.is_volunteer)

  const setTokens = (accessToken, refreshTokenVal) => {
    token.value = accessToken
    refreshToken.value = refreshTokenVal
    localStorage.setItem('access_token', accessToken)
    localStorage.setItem('refresh_token', refreshTokenVal)
  }

  const setUser = (userData) => {
    user.value = userData
  }

  const login = async (phone, password) => {
    const response = await authApi.login({ phone, password })
    const data = response.data.data
    setTokens(data.access_token, data.refresh_token)
    setUser(data.user)
    return data
  }

  const register = async (userData) => {
    const response = await authApi.register(userData)
    const data = response.data.data
    setTokens(data.access_token, data.refresh_token)
    setUser(data.user)
    return data
  }

  const logout = () => {
    user.value = null
    token.value = ''
    refreshToken.value = ''
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
  }

  const checkAuth = async () => {
    try {
      const response = await authApi.getProfile()
      setUser(response.data.data)
      return true
    } catch (error) {
      logout()
      return false
    }
  }

  const updateProfile = async (profileData) => {
    const response = await authApi.updateProfile(profileData)
    setUser(response.data.data)
    return response.data
  }

  const updateHealthProfile = async (healthData) => {
    const response = await userApi.updateHealthProfile(user.value._id, healthData)
    if (user.value) {
      user.value.health_profile = response.data.data
    }
    return response.data
  }

  return {
    user,
    token,
    refreshToken,
    isLoggedIn,
    isMerchant,
    isCommunityLeader,
    isVolunteer,
    setTokens,
    setUser,
    login,
    register,
    logout,
    checkAuth,
    updateProfile,
    updateHealthProfile
  }
})
