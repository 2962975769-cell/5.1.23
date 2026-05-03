import request from './index'

const groupBuyApi = {
  create(data) {
    return request.post('/group-buy/create', data)
  },

  getNearby(params) {
    return request.get('/group-buy/nearby', { params })
  },

  getById(groupBuyId) {
    return request.get(`/group-buy/${groupBuyId}`)
  },

  join(groupBuyId, data) {
    return request.post(`/group-buy/${groupBuyId}/join`, data)
  },

  cancel(groupBuyId) {
    return request.post(`/group-buy/${groupBuyId}/cancel`)
  }
}

export default groupBuyApi
