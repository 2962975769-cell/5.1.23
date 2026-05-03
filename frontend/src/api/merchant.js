import request from './index'

const merchantApi = {
  register(data) {
    return request.post('/merchants/register', data)
  },

  getNearby(params) {
    return request.get('/merchants/nearby', { params })
  },

  getById(merchantId) {
    return request.get(`/merchants/${merchantId}`)
  },

  update(merchantId, data) {
    return request.put(`/merchants/${merchantId}`, data)
  },

  addDish(merchantId, data) {
    return request.post(`/merchants/${merchantId}/dishes`, data)
  },

  updateDish(merchantId, dishId, data) {
    return request.put(`/merchants/${merchantId}/dishes/${dishId}`, data)
  },

  deleteDish(merchantId, dishId) {
    return request.delete(`/merchants/${merchantId}/dishes/${dishId}`)
  },

  getMyItems(params) {
    return request.get('/merchants/my-items', { params })
  }
}

export default merchantApi
