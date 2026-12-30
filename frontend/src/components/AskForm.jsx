import { useState } from 'react'
import { askVideo } from '../api.js'

function formatTime(seconds) {
  const totalSeconds = Math.floor(seconds)
  const minutes = Math.floor(totalSeconds / 60)
  const remainingSeconds = totalSeconds % 60
  return `${minutes}:${String(remainingSeconds).padStart(2, '0')}`
}

function AskForm({ videoId }) {
  const [question, setQuestion] = useState('')
  const [status, setStatus] = useState('idle')
  const [message, setMessage] = useState('')
  const [result, setResult] = useState(null)

  async function handleSubmit(event) {
    event.preventDefault()
    const trimmedQuestion = question.trim()
    if (!trimmedQuestion || status === 'loading') return

    setStatus('loading')
    setMessage('')
    setResult(null)

    try {
      setResult(await askVideo(videoId, trimmedQuestion))
      setStatus('ready')
    } catch (error) {
      setMessage(error.message)
      setStatus('error')
    }
  }

  return (
    <section className="ask-section" aria-labelledby="ask-heading">
      <h2 id="ask-heading">Ask about this video</h2>
      <form className="ask-form" onSubmit={handleSubmit}>
        <label className="visually-hidden" htmlFor="video-question">
          Your question about the video
        </label>
        <div className="input-row">
          <input
            id="video-question"
            type="text"
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Ask a question about the transcript"
            required
          />
          <button type="submit" disabled={status === 'loading' || !question.trim()}>
            {status === 'loading' ? 'Thinking…' : 'Ask question'}
          </button>
        </div>
      </form>

      {status === 'loading' && (
        <p className="form-message" role="status">
          Searching the transcript and preparing an answer…
        </p>
      )}
      {status === 'error' && (
        <p className="form-message form-error" role="alert">{message}</p>
      )}
      {result && (
        <div className="answer-card" aria-live="polite">
          <h3>Answer</h3>
          <p className="answer-text">{result.answer}</p>
          {result.sources.length > 0 && (
            <div className="sources">
              <h3>Sources</h3>
              <ul>
                {result.sources.map((source) => (
                  <li key={`${source.link}-${source.start_time}`}>
                    <a href={source.link} target="_blank" rel="noreferrer">
                      Watch at {formatTime(source.start_time)}
                    </a>
                    <p>{source.text}</p>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  )
}

export default AskForm
