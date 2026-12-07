"use client"

import { createContext, useContext, useState, useCallback, useEffect, type ReactNode } from "react"
import { apiPost, setAccessToken, refreshAccessToken, ApiError } from "./api-client"

export interface User {
  id: string
  mobile_number: string | null
  email: string | null
  full_name: string | null
  date_of_birth: string | null
  is_verified: boolean
  created_at: string
}

interface AuthContextValue {
  user: User | null
  isAuthenticated: boolean
  isLoading: boolean
  requestOtp: (params: { email?: string; mobile_number?: string; mode?: "login" | "register" }) => Promise<void>
  verifyOtp: (params: {
    email?: string
    mobile_number?: string
    code: string
    full_name?: string
  }) => Promise<void>
  logout: () => void
  // Replace the cached user after a change made elsewhere (e.g. adding a
  // backup contact on /account).
  updateUser: (user: User) => void
}

const AuthContext = createContext<AuthContextValue | null>(null)
const STORAGE_KEY = "suvidha_user"

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    // Only the user profile is cached in localStorage; the access token is
    // in memory and is lost on reload. Restore it from the httpOnly refresh
    // cookie. If the server says the session is over, drop the cached user
    // instead of showing "logged in" while every request fails. If the
    // server is just unavailable (5xx/network), stay signed in: the next
    // API call retries the refresh on its own.
    let cancelled = false
    const stored = localStorage.getItem(STORAGE_KEY)
    if (!stored) {
      setIsLoading(false)
      return
    }
    let cached: User | null = null
    try {
      cached = JSON.parse(stored)
    } catch {
      localStorage.removeItem(STORAGE_KEY)
      setIsLoading(false)
      return
    }
    refreshAccessToken().then(({ sessionExpired }) => {
      if (cancelled) return
      if (sessionExpired) {
        localStorage.removeItem(STORAGE_KEY)
      } else {
        setUser(cached)
      }
      setIsLoading(false)
    })
    return () => {
      cancelled = true
    }
  }, [])

  const requestOtp = useCallback(
    async (params: { email?: string; mobile_number?: string; mode?: "login" | "register" }) => {
      await apiPost("/auth/request-otp", params)
    },
    []
  )

  const verifyOtp = useCallback(
    async (params: { email?: string; mobile_number?: string; code: string; full_name?: string }) => {
      const response = await apiPost<{ access_token: string; token_type: string; user: User }>(
        "/auth/verify-otp",
        params
      )
      setAccessToken(response.access_token)
      setUser(response.user)
      localStorage.setItem(STORAGE_KEY, JSON.stringify(response.user))
    },
    []
  )

  const updateUser = useCallback((next: User) => {
    setUser(next)
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next))
  }, [])

  const logout = useCallback(() => {
    // /auth/logout needs the access token, so send it before clearing it
    // (otherwise the server never revokes the refresh token).
    const done = () => setAccessToken(null)
    apiPost("/auth/logout").then(done, done)
    setUser(null)
    localStorage.removeItem(STORAGE_KEY)
  }, [])

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, isLoading, requestOtp, verifyOtp, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error("useAuth must be used within AuthProvider")
  return ctx
}

export { ApiError }