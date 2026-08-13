import axios from 'axios'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export async function processResume(file) {
  const formData = new FormData()
  formData.append('file', file)
  const res = await axios.post(`${API_URL}/api/process`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return res.data
}

export async function exportResult(formattedOutput, fileFormat) {
  const res = await axios.post(
    `${API_URL}/api/export`,
    { formatted_output: formattedOutput, file_format: fileFormat },
    { responseType: 'blob' }
  )
  const blob = new Blob([res.data])
  const url = window.URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fileFormat === 'docx' ? 'dv_projects.docx' : 'dv_projects.txt'
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.URL.revokeObjectURL(url)
}
