import request from './index'

const authApi = {
  register(data) {
    return request.post('/auth/register', data)
  },

  login(data) {
    return request.post('/auth/login', data)
  },

  refresh() {
    return request.post('/auth/refresh')
  },

  getProfile() {
    return request.get('/auth/profile')
  },

  updateProfile(data) {
    return request.put('/auth/profile', data)
  }
}

export default authApi
