import { useState } from 'react'
import AskForm from './components/AskForm.jsx'
import TubesBackground from './components/TubesBackground.jsx'
import VideoInput from './components/VideoInput.jsx'
import './App.css'

function App() {
  const [video, setVideo] = useState(null)

  return (
    <TubesBackground>
      <main className={`app-shell${video ? ' app-shell--chat' : ' app-shell--hero'}`}>
        <section className="welcome">
          <div className="hero-copy">
            {!video && (
              <>
                <p className="eyebrow">YOUR VIDEO, UNDERSTOOD</p>
                <h1 className="hero-title">Clario</h1>
                <p className="intro">
                  Your video, made clear. Ask questions and jump straight to the
                  moments that matter.
                </p>
              </>
            )}
          </div>
          <div className={video ? 'video-toolbar' : 'video-controls'}>
            <VideoInput onVideoCreated={setVideo} />
            {video && (
              <p className="video-result" role="status">
                Video is ready to explore.
              </p>
            )}
          </div>
        </section>
        {video && (
          <div className="video-workspace">
            <section className="chat-panel interactive" aria-label="Video questions and answers">
              <AskForm videoId={video.video_id} />
            </section>
          </div>
        )}

      </main>
    </TubesBackground>
  )
}

export default App
