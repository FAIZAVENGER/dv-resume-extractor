import { useState } from 'react'
import UploadBox from './components/UploadBox.jsx'
import ResultDisplay from './components/ResultDisplay.jsx'
import { processResume, exportResult } from './api.js'
import './App.css'

export default function App() {
  const [file, setFile] = useState(null)
  const [error, setError] = useState(null)
  const [loading, setLoading] = useState(false)
  const [exporting, setExporting] = useState(false)
  const [result, setResult] = useState(null)

  const handleFileSelected = (f, err) => {
    setResult(null)
    setError(err)
    setFile(f)
  }

  const handleRun = async () => {
    if (!file) return
    setLoading(true)
    setError(null)
    try {
      const data = await processResume(file)
      setResult(data)
    } catch (e) {
      const detail = e?.response?.data?.detail
      setError(detail || 'Something went wrong while analyzing the resume.')
    } finally {
      setLoading(false)
    }
  }

  const handleExport = async (format) => {
    if (!result) return
    setExporting(true)
    try {
      await exportResult(result.formatted_output, format)
    } catch (e) {
      setError('Export failed. Please try again.')
    } finally {
      setExporting(false)
    }
  }

  const handleReset = () => {
    setFile(null)
    setResult(null)
    setError(null)
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="eyebrow">DV RESUME PROJECT EXTRACTOR</div>
        <h1>
          Pull the projects out of any
          <br />
          verification résumé.
        </h1>
        <p className="subhead">
          Skills, education, and certifications are noise. Only project names, durations, and
          testbench-creation work survive the trace &mdash; sorted into IP / SoC / MISC channels.
        </p>
        <div className="channel-legend">
          <span><i style={{ background: 'var(--accent-ip)' }} /> IP Verification</span>
          <span><i style={{ background: 'var(--accent-soc)' }} /> SoC Verification</span>
          <span><i style={{ background: 'var(--accent-misc)' }} /> MISC</span>
        </div>
      </header>

      {error && <div className="error-banner">⚠ {error}</div>}

      <main className="app-grid">
        <UploadBox
          file={file}
          onFileSelected={handleFileSelected}
          onRun={handleRun}
          loading={loading}
        />
        <ResultDisplay
          result={result}
          onExport={handleExport}
          exporting={exporting}
          onReset={handleReset}
        />
      </main>

      <footer className="app-footer">
        Extraction by Groq &middot; Formatting enforced by a deterministic rule engine
      </footer>
    </div>
  )
}
