import { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router'

const GoogleCallback = () => {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const [status, setStatus] = useState<'processing' | 'success' | 'error'>('processing')
  const [message, setMessage] = useState('')

  useEffect(() => {
    let hasProcessed = false

    const handleCallback = async () => {
      if (hasProcessed) {
        console.log('Callback already processed, ignoring')
        return
      }
      hasProcessed = true
      try {
        const code = searchParams.get('code')
        const state = searchParams.get('state')
        const error = searchParams.get('error')

        if (error) {
          setStatus('error')
          setMessage(`Authorization failed: ${error}`)

          // Send error to parent window if this is a popup
          if (window.opener) {
            window.opener.postMessage({
              type: 'GOOGLE_AUTH_ERROR',
              error: error
            }, window.location.origin)
          }
          return
        }

        if (!code || !state) {
          setStatus('error')
          setMessage('Missing authorization code or state')

          // Send error to parent window if this is a popup
          if (window.opener) {
            window.opener.postMessage({
              type: 'GOOGLE_AUTH_ERROR',
              error: 'Missing authorization code or state'
            }, window.location.origin)
          }
          return
        }

        // Send success data to parent window if this is a popup
        if (window.opener) {
          window.opener.postMessage({
            type: 'GOOGLE_AUTH_SUCCESS',
            code: code,
            state: state
          }, window.location.origin)

          setStatus('success')
          setMessage('Authorization successful! Closing window...')

          // Close popup after a short delay
          setTimeout(() => {
            window.close()
          }, 1000)
        } else {
          // If not in popup, redirect to advertisements page
          setStatus('success')
          setMessage('Authorization successful! Redirecting...')
          setTimeout(() => {
            navigate('/advertisements')
          }, 2000)
        }

      } catch (error: any) {
        console.error('Google callback error:', error)
        setStatus('error')
        setMessage('Failed to process authorization callback')

        // Send error to parent window if this is a popup
        if (window.opener) {
          window.opener.postMessage({
            type: 'GOOGLE_AUTH_ERROR',
            error: 'Failed to process authorization callback'
          }, window.location.origin)
        }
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
