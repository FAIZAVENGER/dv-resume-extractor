import { useCallback, useRef, useState } from 'react'

export default function UploadBox({ onFileSelected, file, onRun, loading, disabled }) {
  const [dragActive, setDragActive] = useState(false)
  const inputRef = useRef(null)

  const handleFiles = useCallback(
    (files) => {
      if (!files || !files.length) return
      const f = files[0]
      const isValid = /\.(pdf|docx)$/i.test(f.name)
      if (!isValid) {
        onFileSelected(null, 'Only .pdf or .docx files are accepted.')
        return
      }
      onFileSelected(f, null)
    },
    [onFileSelected]
  )

  return (
    <div className="upload-panel">
      <div className="panel-label">
        <span className="dot" />
        INPUT PORT
      </div>

      <div
        className={`dropzone ${dragActive ? 'dropzone--active' : ''} ${file ? 'dropzone--filled' : ''}`}
        onDragOver={(e) => {
          e.preventDefault()
          setDragActive(true)
        }}
        onDragLeave={() => setDragActive(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragActive(false)
          handleFiles(e.dataTransfer.files)
        }}
        onClick={() => inputRef.current?.click()}
        role="button"
        tabIndex={0}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') inputRef.current?.click()
        }}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".pdf,.docx"
          hidden
          onChange={(e) => handleFiles(e.target.files)}
        />

        {file ? (
          <>
            <div className="dropzone-icon">▣</div>
            <div className="dropzone-title">{file.name}</div>
            <div className="dropzone-sub">{(file.size / 1024).toFixed(0)} KB &middot; click to replace</div>
          </>
        ) : (
          <>
            <div className="dropzone-icon">▤</div>
            <div className="dropzone-title">Drop résumé here</div>
            <div className="dropzone-sub">.pdf or .docx &middot; click to browse</div>
          </>
        )}
      </div>

      <button
        className="run-btn"
        disabled={!file || loading || disabled}
        onClick={onRun}
      >
        {loading ? (
          <>
            <span className="spinner" /> ANALYZING
          </>
        ) : (
          'ANALYZE RESUME →'
        )}
      </button>

      <div className="pipeline-trace">
        <PipelineStep label="Parse text" active={loading} />
        <PipelineStep label="Groq extraction" active={loading} />
        <PipelineStep label="Rule engine" active={loading} />
      </div>
    </div>
  )
}

function PipelineStep({ label, active }) {
  return (
    <div className={`pipeline-step ${active ? 'pipeline-step--active' : ''}`}>
      <span className="pipeline-step-bar" />
      {label}
    </div>
  )
}
