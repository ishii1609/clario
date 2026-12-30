import { useState } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import BeamInput from './BeamInput.jsx'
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
    <section className="ask-section interactive" aria-labelledby="ask-heading">
      <h2 id="ask-heading">Ask about this video</h2>
      <form className="ask-form interactive" onSubmit={handleSubmit}>
        <BeamInput
          value={question}
          onChange={setQuestion}
          ariaLabel="Your question about the video"
          placeholder="Ask a question about the transcript"
          className="ask-beam"
          trailing={(
            <button
              className="gold-btn interactive"
              type="submit"
              disabled={status === 'loading' || !question.trim()}
            >
              {status === 'loading' ? 'Thinking…' : 'Send'}
            </button>
          )}
        />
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
          <div className="answer-text">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {result.answer}
            </ReactMarkdown>
          </div>
          {result.sources.length > 0 && (
            <div className="sources">
              <h3>Sources</h3>
              <ul>
                {result.sources.map((source) => (
                  <li key={`${source.link}-${source.start_time}`}>
                    <a className="gold-btn interactive" href={source.link} target="_blank" rel="noreferrer">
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
