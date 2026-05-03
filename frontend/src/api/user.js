import request from './index'

const userApi = {
  getHealthProfile(userId) {
    return request.get(`/users/${userId}/health-profile`)
  },

  updateHealthProfile(userId, data) {
    return request.put(`/users/${userId}/health-profile`, data)
  },

  getPoints(userId) {
    return request.get(`/users/${userId}/points`)
  },

  getOrders(userId, params) {
    return request.get(`/users/${userId}/orders`, { params })
  },

  getGroupBuys(userId) {
    return request.get(`/users/${userId}/group-buys`)
  }
}

export default userApi
