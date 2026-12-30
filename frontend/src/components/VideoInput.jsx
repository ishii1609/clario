import { useState } from 'react'
import BeamInput from './BeamInput.jsx'
import { createVideo } from '../api.js'

function VideoInput({ onVideoCreated }) {
  const [url, setUrl] = useState('')
  const [status, setStatus] = useState('idle')
  const [message, setMessage] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmedUrl = url.trim()
    if (!trimmedUrl || status === 'processing') return

    setStatus('processing')
    setMessage('')
    onVideoCreated(null)

    try {
      const video = await createVideo(trimmedUrl)
      onVideoCreated(video)
      setStatus('ready')
    } catch (error) {
      setMessage(error.message)
      setStatus('error')
    }
  }

  return (
    <form className="video-form interactive" onSubmit={handleSubmit}>
      <BeamInput
        value={url}
        onChange={setUrl}
        ariaLabel="YouTube video link"
        placeholder="Paste a YouTube link"
        className="video-beam"
        trailing={(
          <button
            className="gold-btn interactive"
            type="submit"
            disabled={status === 'processing' || !url.trim()}
          >
            {status === 'processing' ? 'Processing…' : 'Process'}
          </button>
        )}
      />
      {status === 'processing' && (
        <p className="form-message" role="status">
          This can take a little while while we fetch the captions.
        </p>
      )}
      {status === 'error' && (
        <p className="form-message form-error" role="alert">{message}</p>
      )}
    </form>
  )
}

export default VideoInput
