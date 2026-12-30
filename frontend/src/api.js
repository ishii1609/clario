const API_URL = import.meta.env.VITE_API_URL?.replace(/\/+$/, '')

async function request(path, options) {
  if (!API_URL) {
    throw new Error('Set VITE_API_URL in frontend/.env before connecting.')
  }

  let response
  try {
    response = await fetch(`${API_URL}${path}`, options)
  } catch {
    throw new Error('Could not reach the backend. Check that it is running and try again.')
  }

  if (!response.ok) {
    let message = ''
    try {
      const body = await response.json()
      message = typeof body.detail === 'string'
        ? body.detail
        : body.detail?.map((item) => item.msg).join(' ')
    } catch {
      message = ''
    }

    const messageByStatus = {
      400: 'That YouTube link is invalid or unsupported.',
      404: 'This video is unavailable or private.',
      422: 'Captions are unavailable for this video.',
      429: 'YouTube or the AI service is rate limiting requests. Please try again later.',
      502: 'The AI or transcript service could not complete the request.',
      503: 'The backend is not configured to answer yet.',
    }
    throw new Error(message || messageByStatus[response.status] || 'The request could not be completed. Please try again.')
  }

  return response.json()
}

export async function createVideo(url) {
  return request('/videos', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url }),
  })
}

export async function askVideo(videoId, question) {
  return request(`/videos/${encodeURIComponent(videoId)}/ask`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question }),
  })
}
