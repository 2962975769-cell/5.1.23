import request from './index'

const expiredFoodApi = {
  publish(data) {
    return request.post('/expired-food/publish', data)
  },

  getNearby(params) {
    return request.get('/expired-food/nearby', { params })
  },

  getById(itemId) {
    return request.get(`/expired-food/${itemId}`)
  },

  getMerchantItems(params) {
    return request.get('/expired-food/merchant/items', { params })
  },

  getVolunteerDeliveries(params) {
    return request.get('/expired-food/volunteer/deliveries', { params })
  },

  acceptDelivery(itemId) {
    return request.post(`/expired-food/${itemId}/accept-delivery`)
  },

  completeDelivery(itemId, data) {
    return request.post(`/expired-food/${itemId}/complete-delivery`, data)
  },

  cancel(itemId) {
    return request.delete(`/expired-food/${itemId}`)
  }
}

export default expiredFoodApi
