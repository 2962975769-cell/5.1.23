import request from './index'

const orderApi = {
  create(data) {
    return request.post('/orders/create', data)
  },

  getById(orderId) {
    return request.get(`/orders/${orderId}`)
  },

  pay(orderId) {
    return request.post(`/orders/${orderId}/pay`)
  },

  getMerchantOrders(params) {
    return request.get('/orders/merchant/orders', { params })
  },

  optimizeRoute(data) {
    return request.post('/orders/optimize-route', data)
  }
}

export default orderApi
