import request from './index'

const communityLeaderApi = {
  apply(data) {
    return request.post('/community-leader/apply', data)
  },

  getApplications(params) {
    return request.get('/community-leader/applications', { params })
  },

  reviewApplication(applicationId, data) {
    return request.post(`/community-leader/applications/${applicationId}/review`, data)
  },

  getDashboard() {
    return request.get('/community-leader/dashboard')
  },

  assignOrders(data) {
    return request.post('/community-leader/orders/assign', data)
  },

  updateOrderStatus(orderId, data) {
    return request.post(`/community-leader/orders/${orderId}/update-status`, data)
  },

  createCommunityGroupBuy(data) {
    return request.post('/community-leader/community/group-buys', data)
  },

  getStats(params) {
    return request.get('/community-leader/stats', { params })
  }
}

export default communityLeaderApi
