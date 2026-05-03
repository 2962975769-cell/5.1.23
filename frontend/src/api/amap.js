import request from './index'

const amapApi = {
  geocode(address, city) {
    return request.get('/amap/geocode', { params: { address, city } })
  },

  reverseGeocode(latitude, longitude) {
    return request.get('/amap/reverse-geocode', { params: { latitude, longitude } })
  },

  getHeatmap(params) {
    return request.get('/amap/heatmap', { params })
  },

  getDistance(origins, destination) {
    return request.get('/amap/distance', { params: { origins, destination } })
  },

  getWalkingRoute(origin, destination) {
    return request.get('/amap/walking-route', { params: { origin, destination } })
  }
}

export default amapApi
