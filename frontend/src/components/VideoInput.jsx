import { useState } from 'react'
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
    <form className="video-form" onSubmit={handleSubmit}>
      <label className="visually-hidden" htmlFor="video-url">
        YouTube video link
      </label>
      <div className="input-row">
        <input
          id="video-url"
          type="url"
          value={url}
          onChange={(event) => setUrl(event.target.value)}
          placeholder="Paste a YouTube link"
          required
        />
        <button type="submit" disabled={status === 'processing' || !url.trim()}>
          {status === 'processing' ? 'Processing…' : 'Process video'}
          {status !== 'processing' && <span aria-hidden="true">↗</span>}
        </button>
      </div>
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
