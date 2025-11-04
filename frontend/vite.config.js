import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
// 关键：导入 Node.js 内置的 path 模块
import path from 'path'

export default defineConfig({
  plugins: [vue()],  // 启用 Vue 插件
  server: {
    host:'0.0.0.0',
    port: 5173  // 前端默认端口（和后端跨域配置匹配）
  },
  alias: {
      // 明确 @ 指向 src 目录（__dirname 是当前配置文件所在目录的绝对路径）
      '@': path.resolve(__dirname, 'src')
    }

})