const TOKEN_KEY = 'sf_token'
const USER_INFO_KEY = 'sf_user_info'
const REFRESH_TOKEN_KEY = 'sf_refresh_token'

/** 退出登录时清空的存储 key */
const LOGOUT_CLEAR_KEYS = {
  localStorage: [TOKEN_KEY, USER_INFO_KEY, REFRESH_TOKEN_KEY, 'ip_console_projects'],
  sessionStorage: ['ip_projects_prefetch', 'ip_workspace_agent'],
} as const

export function useAuth() {
  const getToken = () => localStorage.getItem(TOKEN_KEY)
  const setToken = (token: string) => localStorage.setItem(TOKEN_KEY, token)
  const removeToken = () => {
    LOGOUT_CLEAR_KEYS.localStorage.forEach((k) => localStorage.removeItem(k))
    LOGOUT_CLEAR_KEYS.sessionStorage.forEach((k) => sessionStorage.removeItem(k))
  }
  const isLoggedIn = () => !!getToken()

  const getUserInfo = () => {
    try {
      const raw = localStorage.getItem(USER_INFO_KEY)
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  }
  const setUserInfo = (info: Record<string, unknown>) => {
    localStorage.setItem(USER_INFO_KEY, JSON.stringify(info))
  }

  return { getToken, setToken, removeToken, isLoggedIn, getUserInfo, setUserInfo }
}
