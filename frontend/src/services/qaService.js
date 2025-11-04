import axios from 'axios'

// 创建Axios实例
const api = axios.create({
  baseURL: 'http://localhost:8000/api', // 后端API基础地址
  timeout: 60000, // 超时时间（与后端一致）
  headers: {
    'Content-Type': 'application/json'
  }
})

// 文档上传接口
export const uploadDocument = (file) => {
  const formData = new FormData()
  formData.append('file', file)
  return api.post('/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data'
    }
  })
}

// 问答接口
export const askQuestion = (question, sessionId) => {
  return api.post('/chat', {
    question,
    session_id: sessionId
  })
}

// 获取会话历史接口
export const getSessionHistory = (sessionId) => {
  return api.get(`/history/${sessionId}`)
}

// 创建新会话接口
export const createNewSession = () => {
  return api.post('/session/new')
}

// 清空会话接口
export const clearSession = (sessionId) => {
  return api.post(`/session/clear/${sessionId}`)
}

// 清空所有会话接口
export const clearAllSessions = () => {
  return api.post('/session/clear-all')
}

export default api