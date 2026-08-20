import { configureStore, combineReducers } from '@reduxjs/toolkit'
import {
  persistStore,
  persistReducer,
  createTransform,
  FLUSH,
  REHYDRATE,
  PAUSE,
  PERSIST,
  PURGE,
  REGISTER,
} from 'redux-persist'
import storage from 'redux-persist/lib/storage'
import authReducer from './slice/AuthSlice'

// ─── Custom Expire Transform ─────
const expireTransform = createTransform(
  (inboundState) => ({
    ...inboundState,
    _persistedAt: Date.now(),
  }),
  // Rehydrate: check expiry
  (outboundState) => {
    const now = Date.now()
    const persistedAt = outboundState?._persistedAt || now
    const week = 1000 * 60 * 60 * 24 * 7

    if (now - persistedAt > week) {
      // Expired → force logout
      return {
        user: null,
        accessToken: null,
        refreshToken: null,
        isAuthenticated: false,
      }
    }
    return outboundState
  },
  { whitelist: ['auth'] }
)

// ─── Persist Config ────────────────────────────────────────
const persistConfig = {
  key: 'signalfire',
  storage,
  whitelist: ['auth'],
  transforms: [expireTransform],
}

const rootReducer = combineReducers({
  auth: authReducer,
})

const persistedReducer = persistReducer(persistConfig, rootReducer)

export const store = configureStore({
  reducer: persistedReducer,
  middleware: (getDefaultMiddleware) =>
    getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: [FLUSH, REHYDRATE, PAUSE, PERSIST, PURGE, REGISTER],
      },
    }),
})

export const persistor = persistStore(store)