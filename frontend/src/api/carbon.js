import request from './index'

const carbonApi = {
  calculate(data) {
    return request.post('/carbon/calculate', data)
  },

  getOrderCarbon(orderId) {
    return request.get(`/carbon/order/${orderId}`)
  },

  getUserStats(params) {
    return request.get('/carbon/user/stats', { params })
  },

  getLeaderboard(params) {
    return request.get('/carbon/leaderboard', { params })
  }
}

export default carbonApi
