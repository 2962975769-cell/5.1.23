import request from './index'

const healthApi = {
  filterDishes(data) {
    return request.post('/health/filter-dishes', data)
  },

  getDishHealthScore(dishId) {
    return request.get(`/health/dishes/${dishId}/health-score`)
  },

  getRecommendations() {
    return request.get('/health/recommendations')
  },

  getFilteredMerchantDishes(merchantId) {
    return request.get(`/health/merchant/${merchantId}/dishes/filtered`)
  }
}

export default healthApi
