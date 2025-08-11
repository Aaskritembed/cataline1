import { useState } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import { Upload, X, FileVideo, Calendar, Clock, ExternalLink } from 'lucide-react'
import axios from 'axios'

interface AddAdvertisementModalProps {
  children: React.ReactNode
  onUploadSuccess?: () => void
}

interface FormData {
  title: string
  description: string
  category: string
  scheduledStart: string
  scheduledEnd: string
  priority: string
  tags: string
  videoFile: File | null
}

const AddAdvertisementModal = ({ children, onUploadSuccess }: AddAdvertisementModalProps) => {
  const [open, setOpen] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [dragActive, setDragActive] = useState(false)
  const [isAuthorizing, setIsAuthorizing] = useState(false)
  const [isAuthorized, setIsAuthorized] = useState(false)
  const [formData, setFormData] = useState<FormData>({
    title: '',
    description: '',
    category: '',
    scheduledStart: '',
    scheduledEnd: '',
    priority: 'medium',
    tags: '',
    videoFile: null
  })

  const handleInputChange = (field: keyof FormData, value: string) => {
    setFormData(prev => ({
      ...prev,
      [field]: value
    }))
  }

  const handleFileSelect = (file: File) => {
    // Validate file type
    const allowedTypes = ['video/mp4', 'video/avi', 'video/mov', 'video/mkv', 'video/webm']
    if (!allowedTypes.includes(file.type)) {
      alert('Please select a valid video file (MP4, AVI, MOV, MKV, WebM)')
      return
    }

    // Validate file size (max 10GB for 8K videos)
    const maxSize = 10 * 1024 * 1024 * 1024 // 10GB in bytes
    if (file.size > maxSize) {
      alert('File size must be less than 10GB')
      return
    }

    setFormData(prev => ({
      ...prev,
      videoFile: file
    }))
  }

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)

    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      handleFileSelect(e.dataTransfer.files[0])
    }
  }

  const handleFileInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      handleFileSelect(e.target.files[0])
    }
  }

  const removeFile = () => {
    setFormData(prev => ({
      ...prev,
      videoFile: null
    }))
  }

  const formatFileSize = (bytes: number) => {
    if (bytes === 0) return '0 Bytes'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const handleGoogleAuth = async () => {
    setIsAuthorizing(true)
    try {
      const token = localStorage.getItem('user_access_token')
      const response = await axios.get(`${import.meta.env.VITE_API_BASE_URL}/google/auth-url`, {
        headers: { Authorization: `Bearer ${token}` }
      })

      const { auth_url, state } = response.data

      // Open Google OAuth in popup
      const popup = window.open(
        auth_url,
        'google-auth',
        'width=500,height=600,scrollbars=yes,resizable=yes'
      )

      // Flag to prevent duplicate processing
      let isProcessing = false

      // Listen for messages from popup
      const handleMessage = async (event: MessageEvent) => {
        // Verify origin for security
        if (event.origin !== window.location.origin) {
          return
        }

        // Prevent duplicate processing
        if (isProcessing) {
          console.log('Already processing auth message, ignoring duplicate')
          return
        }

        if (event.data.type === 'GOOGLE_AUTH_SUCCESS') {
          isProcessing = true
          const { code, state: receivedState } = event.data

          // Verify state matches
          if (receivedState !== state) {
            console.error('State mismatch in popup message')
            setIsAuthorizing(false)
            isProcessing = false
            return
          }

          try {
            console.log('Exchanging code for tokens...')
            // Exchange code for tokens
            await axios.post(`${import.meta.env.VITE_API_BASE_URL}/google/callback`, {
              code,
              state: receivedState
            }, {
              headers: { Authorization: `Bearer ${token}` }
            })

            console.log('Token exchange successful')
            // Success - check auth status and close popup
            await checkAuthStatus()
            popup?.close()
            setIsAuthorizing(false)
          } catch (error: any) {
            console.error('Token exchange failed:', error)
            setIsAuthorizing(false)
          }
          isProcessing = false
        } else if (event.data.type === 'GOOGLE_AUTH_ERROR') {
          console.error('Google auth error from popup:', event.data.error)
          setIsAuthorizing(false)
          popup?.close()
        }
      }

      // Add message listener
      window.addEventListener('message', handleMessage)

      // Listen for popup close (fallback)
      const checkClosed = setInterval(() => {
        if (popup?.closed) {
          clearInterval(checkClosed)
          window.removeEventListener('message', handleMessage)
          setIsAuthorizing(false)
        }
      }, 1000)

      // Cleanup function for timeout
      const cleanup = () => {
        clearInterval(checkClosed)
        window.removeEventListener('message', handleMessage)
      }

      // Set a timeout to cleanup if popup doesn't respond
      setTimeout(() => {
        if (!popup?.closed) {
          console.log('Auth timeout, cleaning up...')
          cleanup()
          setIsAuthorizing(false)
        }
      }, 300000) // 5 minutes timeout

    } catch (error) {
      console.error('Google auth failed:', error)
      alert('Failed to start Google authorization')
      setIsAuthorizing(false)
    }
  }

  const checkAuthStatus = async () => {
    try {
      const token = localStorage.getItem('user_access_token')
      // You could add an endpoint to check if user has valid Google tokens
      setIsAuthorized(true)
    } catch (error) {
      setIsAuthorized(false)
    }
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    // Validate required fields
    if (!formData.title || !formData.description || !formData.videoFile) {
      alert('Please fill in all required fields and select a video file')
      return
    }

    setIsUploading(true)

    try {
      const token = localStorage.getItem('user_access_token')
      const uploadFormData = new FormData()

      uploadFormData.append('file', formData.videoFile)
      uploadFormData.append('title', formData.title)
      uploadFormData.append('description', formData.description || '')
      uploadFormData.append('category', formData.category || '')
      uploadFormData.append('priority', formData.priority)
      uploadFormData.append('tags', formData.tags || '')

      if (formData.scheduledStart) {
        uploadFormData.append('scheduled_start', formData.scheduledStart)
      }
      if (formData.scheduledEnd) {
        uploadFormData.append('scheduled_end', formData.scheduledEnd)
      }

      const response = await axios.post(`${import.meta.env.VITE_API_BASE_URL}/advertisements/upload`, uploadFormData, {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'multipart/form-data'
        },
        onUploadProgress: (progressEvent) => {
          if (progressEvent.total) {
            const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total)
            console.log(`Upload progress: ${percentCompleted}%`)
          }
        }
      })

      // Reset form and close modal
      setFormData({
        title: '',
        description: '',
        category: '',
        scheduledStart: '',
        scheduledEnd: '',
        priority: 'medium',
        tags: '',
        videoFile: null
      })
      setOpen(false)

      // Show success message with public link
      const { public_link } = response.data
      alert(`Advertisement uploaded successfully! Public link: ${public_link}`)

      // Call the success callback to refresh the list
      if (onUploadSuccess) {
        onUploadSuccess()
      }

    } catch (error: any) {
      console.error('Upload failed:', error)
      if (error.response?.status === 401 && error.response?.data?.detail?.includes('Google Drive')) {
        alert('Google Drive access not authorized. Please authorize first.')
        setIsAuthorized(false)
      } else {
        alert(error.response?.data?.detail || 'Upload failed. Please try again.')
      }
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {children}
      </DialogTrigger>
      <DialogContent className="sm:max-w-[600px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Upload New Advertisement</DialogTitle>
          <DialogDescription>
            Upload a new 8K video advertisement for your digital skyboard displays.
          </DialogDescription>
        </DialogHeader>
        
        <form onSubmit={handleSubmit} className="space-y-6">
          {/* Google Drive Authorization */}
          {!isAuthorized && (
            <div className="space-y-3 p-4 bg-blue-50 dark:bg-blue-950/20 rounded-lg border border-blue-200 dark:border-blue-800">
              <div className="flex items-center space-x-2">
                <ExternalLink className="w-5 h-5 text-blue-600" />
                <h3 className="font-medium text-blue-900 dark:text-blue-100">Google Drive Authorization Required</h3>
              </div>
              <p className="text-sm text-blue-700 dark:text-blue-200">
                To upload advertisements, we need access to your Google Drive to store the video files.
                Your files will be made publicly accessible so IoT devices can download them directly.
              </p>
              <Button
                type="button"
                onClick={handleGoogleAuth}
                disabled={isAuthorizing}
                className="w-full"
                variant="outline"
              >
                {isAuthorizing ? (
                  <>
                    <div className="w-4 h-4 border-2 border-current border-t-transparent rounded-full animate-spin mr-2" />
                    Authorizing...
                  </>
                ) : (
                  <>
                    <ExternalLink className="w-4 h-4 mr-2" />
                    Authorize Google Drive Access
                  </>
                )}
              </Button>
            </div>
          )}

          {/* Video Upload Area */}
          <div className="space-y-2">
            <Label htmlFor="video-upload">Video File *</Label>
            <div
              className={`border-2 border-dashed rounded-lg p-6 text-center transition-colors ${
                dragActive 
                  ? 'border-primary bg-primary/5' 
                  : 'border-border hover:border-primary/50'
              }`}
              onDragEnter={handleDrag}
              onDragLeave={handleDrag}
              onDragOver={handleDrag}
              onDrop={handleDrop}
            >
              {formData.videoFile ? (
                <div className="space-y-3">
                  <div className="flex items-center justify-center space-x-2">
                    <FileVideo className="w-8 h-8 text-primary" />
                    <div className="text-left">
                      <p className="font-medium">{formData.videoFile.name}</p>
                      <p className="text-sm text-muted-foreground">
                        {formatFileSize(formData.videoFile.size)}
                      </p>
                    </div>
                    <Button
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={removeFile}
                    >
                      <X className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="space-y-3">
                  <Upload className="w-12 h-12 text-muted-foreground mx-auto" />
                  <div>
                    <p className="text-lg font-medium">Drop your video file here</p>
                    <p className="text-sm text-muted-foreground">
                      or click to browse (MP4, AVI, MOV, MKV, WebM - Max 10GB)
                    </p>
                  </div>
                  <input
                    id="video-upload"
                    type="file"
                    accept="video/*"
                    onChange={handleFileInputChange}
                    className="hidden"
                  />
                  <Button
                    type="button"
                    variant="outline"
                    onClick={() => document.getElementById('video-upload')?.click()}
                  >
                    Select File
                  </Button>
                </div>
              )}
            </div>
          </div>

          {/* Basic Information */}
          <div className="grid grid-cols-1 gap-4">
            <div className="space-y-2">
              <Label htmlFor="title">Advertisement Title *</Label>
              <Input
                id="title"
                placeholder="Enter advertisement title"
                value={formData.title}
                onChange={(e) => handleInputChange('title', e.target.value)}
                required
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="description">Description *</Label>
              <Textarea
                id="description"
                placeholder="Describe your advertisement"
                value={formData.description}
                onChange={(e) => handleInputChange('description', e.target.value)}
                rows={3}
                required
              />
            </div>
          </div>

          {/* Category and Priority */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="category">Category</Label>
              <Select value={formData.category} onValueChange={(value) => handleInputChange('category', value)}>
                <SelectTrigger>
                  <SelectValue placeholder="Select category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="retail">Retail</SelectItem>
                  <SelectItem value="food">Food & Beverage</SelectItem>
                  <SelectItem value="automotive">Automotive</SelectItem>
                  <SelectItem value="technology">Technology</SelectItem>
                  <SelectItem value="healthcare">Healthcare</SelectItem>
                  <SelectItem value="entertainment">Entertainment</SelectItem>
                  <SelectItem value="other">Other</SelectItem>
                </SelectContent>
              </Select>
            </div>

            <div className="space-y-2">
              <Label htmlFor="priority">Priority</Label>
              <Select value={formData.priority} onValueChange={(value) => handleInputChange('priority', value)}>
                <SelectTrigger>
                  <SelectValue placeholder="Select priority" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="low">Low</SelectItem>
                  <SelectItem value="medium">Medium</SelectItem>
                  <SelectItem value="high">High</SelectItem>
                  <SelectItem value="urgent">Urgent</SelectItem>
                </SelectContent>
              </Select>
            </div>
          </div>

          {/* Schedule */}
          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-2">
              <Label htmlFor="start-date">
                <Calendar className="w-4 h-4 inline mr-1" />
                Start Date
              </Label>
              <Input
                id="start-date"
                type="datetime-local"
                value={formData.scheduledStart}
                onChange={(e) => handleInputChange('scheduledStart', e.target.value)}
              />
            </div>

            <div className="space-y-2">
              <Label htmlFor="end-date">
                <Clock className="w-4 h-4 inline mr-1" />
                End Date
              </Label>
              <Input
                id="end-date"
                type="datetime-local"
                value={formData.scheduledEnd}
                onChange={(e) => handleInputChange('scheduledEnd', e.target.value)}
              />
            </div>
          </div>

          {/* Tags */}
          <div className="space-y-2">
            <Label htmlFor="tags">Tags</Label>
            <Input
              id="tags"
              placeholder="Enter tags separated by commas"
              value={formData.tags}
              onChange={(e) => handleInputChange('tags', e.target.value)}
            />
            <p className="text-xs text-muted-foreground">
              Add relevant tags to help organize and search your advertisements
            </p>
          </div>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              Cancel
            </Button>
            <Button
              type="submit"
              disabled={isUploading || !isAuthorized}
              className="text-white"
            >
              {isUploading ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin mr-2" />
                  Uploading to Google Drive...
                </>
              ) : !isAuthorized ? (
                <>
                  <ExternalLink className="w-4 h-4 mr-2" />
                  Authorize Google Drive First
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4 mr-2" />
                  Upload to Google Drive
                </>
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}

export default AddAdvertisementModal
