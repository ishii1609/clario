import { useState } from 'react'
import AskForm from './components/AskForm.jsx'
import VideoInput from './components/VideoInput.jsx'
import './App.css'

function App() {
  const [video, setVideo] = useState(null)

  return (
    <main className="app-shell">
      <header className="site-header">
        <a className="brand" href="/" aria-label="Clario home">
          <span className="brand-mark" aria-hidden="true">C</span>
          <span>clario</span>
        </a>
        <span className="header-label">VIDEO KNOWLEDGE, UNLOCKED</span>
      </header>

      <section className="welcome">
        <p className="eyebrow">YOUR VIDEO, UNDERSTOOD</p>
        <h1>Make every minute<br />make sense.</h1>
        <p className="intro">
          Drop in a YouTube link. Get the ideas, answers, and moments that
          matter.
        </p>
        <VideoInput onVideoCreated={setVideo} />
        {video && (
          <>
            <p className="video-result" role="status">
              Video {video.video_id} is ready to explore.
            </p>
            <AskForm videoId={video.video_id} />
          </>
        )}
      </section>

      <footer className="site-footer">
        <span>Built for curious minds.</span>
        <span>Powered by your video library</span>
      </footer>
    </main>
  )
}

export default App
