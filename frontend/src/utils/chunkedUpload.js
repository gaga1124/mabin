import api from './api'

/**
 * 大文件分片上传工具
 */
export class ChunkedUploader {
  constructor(file, options = {}) {
    this.file = file
    this.chunkSize = options.chunkSize || 2 * 1024 * 1024 // 默认 2MB
    this.onProgress = options.onProgress || (() => {})
    this.uploadId = null
    this.totalChunks = Math.ceil(file.size / this.chunkSize)
  }

  async start() {
    try {
      // 1. 初始化上传任务
      const initRes = await api.post('/utils/chunked-upload/initiate/', {
        file_name: this.file.name,
        file_size: this.file.size,
        total_chunks: this.totalChunks
      })
      this.uploadId = initRes.data.upload_id

      // 2. 循环上传分片
      for (let i = 0; i < this.totalChunks; i++) {
        const start = i * this.chunkSize
        const end = Math.min(this.file.size, start + this.chunkSize)
        const chunk = this.file.slice(start, end)

        const formData = new FormData()
        formData.append('chunk', chunk)
        formData.append('chunk_index', i)

        await api.post(`/utils/chunked-upload/${this.uploadId}/upload-chunk/`, formData)
        
        // 触发进度回调
        this.onProgress({
          percent: Math.round(((i + 1) / this.totalChunks) * 100),
          currentChunk: i + 1,
          totalChunks: this.totalChunks
        })
      }

      // 3. 完成上传（合并分片）
      const completeRes = await api.post(`/utils/chunked-upload/${this.uploadId}/complete/`)
      return completeRes.data
    } catch (error) {
      console.error('Chunked upload failed:', error)
      throw error
    }
  }
}
