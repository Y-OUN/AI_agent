import { defineStore } from 'pinia'
import {
  uploadDocument,
  askQuestion,
  getSessionHistory,
  createNewSession,
  clearSession,
  clearAllSessions
} from '../services/qaService'

export const useQaStore = defineStore('qa', {
  state: () => ({
    // 文档相关状态
    uploadedDoc: null, // 已上传的文档信息
    isDocUploading: false, // 文档上传中状态
    docUploadProgress: 0, // 文档上传进度

    // 会话相关状态
    currentSessionId: 'default', // 当前会话ID
    sessions: [], // 所有会话列表
    chatHistory: [], // 当前会话的聊天历史

    // 问答相关状态
    isAnswering: false, // 回答生成中状态
    errorMessage: '' // 错误信息
  }),

  actions: {
    // 上传文档
    async uploadDoc(file) {
      try {
        this.isDocUploading = true
        this.errorMessage = ''

        const response = await uploadDocument(file, {
          onUploadProgress: (progressEvent) => {
            this.docUploadProgress = Math.round(
              (progressEvent.loaded * 100) / progressEvent.total
            )
          }
        })

        this.uploadedDoc = response.data
        this.isDocUploading = false
        this.docUploadProgress = 0
        return response.data
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '文档上传失败，请重试'
        this.isDocUploading = false
        this.docUploadProgress = 0
        throw error
      }
    },

    // 提问
    async askQuestion(question) {
      try {
        this.isAnswering = true
        this.errorMessage = ''

        // 添加用户问题到历史记录
        this.chatHistory.push({
          role: 'user',
          content: question,
          timestamp: new Date().toISOString()
        })

        const response = await askQuestion(question, this.currentSessionId)

        // 添加AI回答到历史记录
        this.chatHistory.push({
          role: 'assistant',
          content: response.data.answer,
          timestamp: new Date().toISOString()
        })

        this.isAnswering = false
        return response.data
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '获取回答失败，请重试'
        this.isAnswering = false

        // 移除失败的用户问题记录
        this.chatHistory.pop()
        throw error
      }
    },

    // 获取会话历史
    async fetchSessionHistory(sessionId) {
      try {
        this.errorMessage = ''
        const response = await getSessionHistory(sessionId)
        this.chatHistory = response.data.history
        this.currentSessionId = sessionId
        return response.data
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '获取历史记录失败'
        throw error
      }
    },

    // 创建新会话
    async createNewSession() {
      try {
        this.errorMessage = ''
        const response = await createNewSession()
        const newSessionId = response.data.session_id

        // 添加新会话到会话列表
        this.sessions.push({
          id: newSessionId,
          name: `会话 ${this.sessions.length + 1}`,
          createdAt: new Date().toISOString()
        })

        // 切换到新会话
        this.currentSessionId = newSessionId
        this.chatHistory = []
        return newSessionId
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '创建新会话失败'
        throw error
      }
    },

    // 清空当前会话
    async clearCurrentSession() {
      try {
        this.errorMessage = ''
        await clearSession(this.currentSessionId)
        this.chatHistory = []
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '清空会话失败'
        throw error
      }
    },

    // 清空所有会话
    async clearAllSessions() {
      try {
        this.errorMessage = ''
        await clearAllSessions()
        this.sessions = []
        this.chatHistory = []
        this.currentSessionId = 'default'
      } catch (error) {
        this.errorMessage = error.response?.data?.message || '清空所有会话失败'
        throw error
      }
    },

    // 切换会话
    async switchSession(sessionId) {
      try {
        await this.fetchSessionHistory(sessionId)
      } catch (error) {
        console.error('切换会话失败:', error)
      }
    },

    // 重置文档状态
    resetDocState() {
      this.uploadedDoc = null
      this.isDocUploading = false
      this.docUploadProgress = 0
    },

    // 清除错误信息
    clearError() {
      this.errorMessage = ''
    }
  }
})