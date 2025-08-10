import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import axios from 'axios'

const GoogleCallback = () => {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [status, setStatus] = useState<'processing' | 'success' | 'error'>('processing')
  const [message, setMessage] = useState('')

  useEffect(() => {
    const handleCallback = async () => {
      try {
        const code = searchParams.get('code')
        const state = searchParams.get('state')
        const error = searchParams.get('error')

        if (error) {
          setStatus('error')
          setMessage(`Authorization failed: ${error}`)
          return
        }

        if (!code || !state) {
          setStatus('error')
          setMessage('Missing authorization code or state')
          return
        }

        // Verify state matches what we stored
        const storedState = localStorage.getItem('google_oauth_state')
        if (state !== storedState) {
          setStatus('error')
          setMessage('Invalid state parameter')
          return
        }

        // Clean up stored state
        localStorage.removeItem('google_oauth_state')

        // Exchange code for tokens
        const token = localStorage.getItem('user_access_token')
        await axios.post(`${import.meta.env.VITE_API_BASE_URL}/google/callback`, {
          code,
          state
        }, {
          headers: { Authorization: `Bearer ${token}` }
        })

        setStatus('success')
        setMessage('Google Drive access authorized successfully!')
        
        // Close popup if this is running in a popup
        if (window.opener) {
          window.close()
        } else {
          // Redirect to advertisements page
          setTimeout(() => {
            navigate('/advertisements')
          }, 2000)
        }

      } catch (error: any) {
        console.error('Google callback error:', error)
        setStatus('error')
        setMessage(error.response?.data?.detail || 'Failed to authorize Google Drive access')
      }
    }

    handleCallback()
  }, [searchParams, navigate])

  return (
    <div className="min-h-screen flex items-center justify-center bg-background">
      <div className="max-w-md w-full mx-auto p-6">
        <div className="text-center space-y-4">
          {status === 'processing' && (
            <>
              <div className="w-12 h-12 border-4 border-primary border-t-transparent rounded-full animate-spin mx-auto"></div>
              <h2 className="text-xl font-semibold">Processing Authorization...</h2>
              <p className="text-muted-foreground">Please wait while we set up your Google Drive access.</p>
            </>
          )}
          
          {status === 'success' && (
            <>
              <div className="w-12 h-12 bg-green-500 rounded-full flex items-center justify-center mx-auto">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                </svg>
              </div>
              <h2 className="text-xl font-semibold text-green-600">Success!</h2>
              <p className="text-muted-foreground">{message}</p>
              {!window.opener && (
                <p className="text-sm text-muted-foreground">Redirecting to advertisements page...</p>
              )}
            </>
          )}
          
          {status === 'error' && (
            <>
              <div className="w-12 h-12 bg-red-500 rounded-full flex items-center justify-center mx-auto">
                <svg className="w-6 h-6 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <h2 className="text-xl font-semibold text-red-600">Authorization Failed</h2>
              <p className="text-muted-foreground">{message}</p>
              {!window.opener && (
                <button 
                  onClick={() => navigate('/advertisements')}
                  className="mt-4 px-4 py-2 bg-primary text-primary-foreground rounded-md hover:bg-primary/90"
                >
                  Return to Advertisements
                </button>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}

export default GoogleCallback
