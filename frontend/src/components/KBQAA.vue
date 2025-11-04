<template>
  <el-upload
    class="doc-upload"
    action="#"
    :auto-upload="false"
    :on-change="handleFileChange"
    :file-list="fileList"
    :accept="'.docx,.pdf,.xlsx,.txt,.csv'"
    list-type="text"
  >
    <el-button
      type="primary"
      icon="Upload"
      :disabled="isDocUploading"
    >
      {{ isDocUploading ? '上传中...' : '选择文档' }}
    </el-button>

    <el-progress
      v-if="isDocUploading"
      :percentage="docUploadProgress"
      class="upload-progress"
      :stroke-width="6"
    ></el-progress>
  </el-upload>

  <el-card
    v-if="uploadedDoc"
    class="uploaded-doc-card"
    shadow="hover"
  >
    <div class="doc-info">
      <el-icon class="doc-icon"><Files /></el-icon>
      <div class="doc-details">
        <div class="doc-name">{{ uploadedDoc.filename }}</div>
        <div class="doc-meta">
          <span>大小: {{ formatFileSize(uploadedDoc.size) }}</span>
          <span>上传时间: {{ formatDate(uploadedDoc.upload_time) }}</span>
        </div>
      </div>
      <el-button
        type="text"
        icon="Delete"
        @click="handleRemoveDoc"
        class="remove-doc-btn"
      ></el-button>
    </div>
  </el-card>

  <el-message
    v-if="errorMessage"
    type="error"
    @close="clearError"
  >
    {{ errorMessage }}
  </el-message>

  <!-- 输入框 -->
  <div class="mt-4">
    <el-input
      v-model="input1"
      style="max-width: 600px"
      placeholder="Please input"
      class="input-with-select"
      clearable="true"
      @keydown.enter="ASK"
    >
      <template #prepend>
        <el-select v-model="select" placeholder="Select" style="width: 115px">
          <el-option label="Restaurant" value="1" />
          <el-option label="Order No." value="2" />
          <el-option label="Tel" value="3" />
        </el-select>
      </template>
      <template #append>
        <el-button :icon="Search" @click="ASK"/>
      </template>
    </el-input>
  </div>

  <!-- 输出内容 -->
  <div class="mt-4" v-if="result">
    <div class="text-gray-600 mb-2">回答结果：</div>
    <div class="p-3 border rounded-lg bg-gray-50">
      {{ result }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useQaStore } from '../stores/qaStore'
import { Files, Delete, Upload, Search } from '@element-plus/icons-vue'

const qaStore = useQaStore()
const fileList = ref([])
const input1 = ref('')
const result = ref('')

// 计算属性
const isDocUploading = computed(() => qaStore.isDocUploading)
const docUploadProgress = computed(() => qaStore.docUploadProgress)
const uploadedDoc = computed(() => qaStore.uploadedDoc)
const errorMessage = computed(() => qaStore.errorMessage)

// 处理文件选择
const handleFileChange = async (uploadFile) => {
  fileList.value = [uploadFile]
  try {
    await qaStore.uploadDoc(uploadFile.raw)
  } catch (error) {
    fileList.value = []
  }
}

// 移除已上传的文档
const handleRemoveDoc = () => {
  qaStore.resetDocState()
  fileList.value = []
}

// 清除错误信息
const clearError = () => {
  qaStore.clearError()
}

// 格式化文件大小
const formatFileSize = (bytes) => {
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB'
}

// 格式化日期
const formatDate = (dateString) => {
  const date = new Date(dateString)
  return date.toLocaleString()
}

// 调用大模型搜索
const ASK = async () => { // 使用 async 函数
  const question = input1.value
  input1.value=""
  if (!question) {
    result.value = '请输入问题'
    return
  }
  try {
    result.value = '请求中...'
    const response = await qaStore.askQuestion(question)
    result.value = response.answer
  } catch (error) {
    result.value = '请求失败，请重试'
  }
}
</script>

<style scoped>
.doc-upload {
  margin-bottom: 20px;
}

.upload-progress {
  margin-top: 10px;
  width: 300px;
}

.uploaded-doc-card {
  max-width: 600px;
  margin-bottom: 20px;
}

.doc-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.doc-icon {
  font-size: 24px;
  color: #409eff;
  margin-right: 12px;
}

.doc-details {
  flex: 1;
}

.doc-name {
  font-weight: 500;
  margin-bottom: 4px;
}

.doc-meta {
  font-size: 12px;
  color: #666;
  display: flex;
  gap: 16px;
}

.remove-doc-btn {
  color: #f56c6c;
}

.input-with-select .el-input-group__prepend {
  background-color: var(--el-fill-color-blank);
}

.mt-4 {
  margin-top: 16px;
}
.text-gray-600 {
  color: #666;
}
.border {
  border: 1px solid #e5e7eb;
}
.rounded-lg {
  border-radius: 8px;
}
.bg-gray-50 {
  background-color: #f9fafb;
}
.p-3 {
  padding: 12px;
}
</style>
