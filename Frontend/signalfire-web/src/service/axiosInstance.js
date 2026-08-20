import axios from 'axios'
import { store } from '../app/store'
import { setCredentials, logout } from '../features/auth/authSlice'


// ─── Base Config ─────────────────────────────────────────
const axiosInstance = axios.create({
  baseURL: 'http://127.0.0.1:8000/api/v1',
  timeout: 10000,
})


// ─── State for Token Refresh ─────────────────────────────
let isRefreshing = false
let failedQueue = []

const processQueue = (error, token = null) => {
  failedQueue.forEach((prom) => {
    if (error) {
      prom.reject(error)
    } else {
      prom.resolve(token)
    }
  })
  failedQueue = []
}


// ─── Request Interceptor ─────────────────────────────────
axiosInstance.interceptors.request.use(
  (config) => {
    const state = store.getState()
    const token = state.auth.accessToken

    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)


// ─── Response Interceptor ────────────────────────────────
axiosInstance.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config

    // If error is not 401, or it's already a refresh request, reject immediately
    if (error.response?.status !== 401 || originalRequest._retry) {
      return Promise.reject(error)
    }

    if (isRefreshing) {
      // Queue this request while refresh is in progress
      return new Promise((resolve, reject) => {
        failedQueue.push({ resolve, reject })
      })
        .then((token) => {
          originalRequest.headers.Authorization = `Bearer ${token}`
          return axiosInstance(originalRequest)
        })
        .catch((err) => Promise.reject(err))
    }

    originalRequest._retry = true
    isRefreshing = true

    const state = store.getState()
    const refreshToken = state.auth.refreshToken

    if (!refreshToken) {
      store.dispatch(logout())
      window.location.href = '/login'
      return Promise.reject(error)
    }

    try {
      // Call Django refresh endpoint
      const response = await axios.post(
        'http://127.0.0.1:8000/api/v1/accounts/auth/refresh/',
        { refresh: refreshToken },
        { headers: { 'Content-Type': 'application/json' } }
      )

      const { access, refresh } = response.data

      // Update Redux store with new tokens
      store.dispatch(
        setCredentials({
          user: state.auth.user,
          access,
          refresh,
        })
      )

      // Retry all queued requests with new token
      processQueue(null, access)

      // Retry original request
      originalRequest.headers.Authorization = `Bearer ${access}`
      return axiosInstance(originalRequest)
    } catch (refreshError) {
      processQueue(refreshError, null)
      store.dispatch(logout())
      window.location.href = '/login'
      return Promise.reject(refreshError)
    } finally {
      isRefreshing = false
    }
  }
)

export default axiosInstance