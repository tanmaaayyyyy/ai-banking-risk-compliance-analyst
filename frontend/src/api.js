import axios from 'axios'

const api = axios.create({ baseURL: '/api/v1' })

export const uploadDocument = (file, docType, onProgress) => {
  const form = new FormData()
  form.append('file', file)
  form.append('doc_type', docType)
  return api.post('/documents/upload', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
    onUploadProgress: e => onProgress && onProgress(Math.round((e.loaded * 100) / e.total)),
  })
}

export const listDocuments = () => api.get('/documents/')
export const deleteDocument = id => api.delete(`/documents/${id}`)

export const submitQuery = (question, sessionId) =>
  api.post('/query/analyze', { question, session_id: sessionId })

export const getQueryResult = id => api.get(`/query/${id}`)

export const getHistory = (limit = 20) => api.get(`/history/?limit=${limit}`)
export const getStats = () => api.get('/history/stats')
export const submitFeedback = data => api.post('/history/feedback', data)

export const listCustomers = () => api.get('/customers/')
export const createCustomer = data => api.post('/customers/', data)

export const predictApproval = data => api.post('/simulator/predict', data)
