import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import {
  Plus,
  Calendar,
  Clock,
  Play,
  Trash2,
  FileVideo,
  Edit
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import axios from 'axios'

interface Advertisement {
  id: number
  title: string
  description?: string
  category?: string
  file_size?: number
  duration?: string
  resolution: string
  public_share_link: string
  status: string
}

interface AdvertisementLink {
  advertisement_id: number
  play_type: string
  scheduled_start?: string
  scheduled_end?: string
  priority: number
}

interface AdvertisementSchedulerProps {
  advertisements: AdvertisementLink[]
  onAdvertisementsChange: (advertisements: AdvertisementLink[]) => void
}

const AdvertisementScheduler = ({ advertisements, onAdvertisementsChange }: AdvertisementSchedulerProps) => {
  const [availableAds, setAvailableAds] = useState<Advertisement[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [showAddDialog, setShowAddDialog] = useState(false)
  const [validationError, setValidationError] = useState<string | null>(null)
  
  // Form state for adding advertisement
  const [selectedAdId, setSelectedAdId] = useState<string>('')
  const [playType, setPlayType] = useState<string>('main')
  const [scheduledStart, setScheduledStart] = useState<string>('')
  const [scheduledEnd, setScheduledEnd] = useState<string>('')
  const [priority, setPriority] = useState<string>('1')

  useEffect(() => {
    fetchAdvertisements()
  }, [])

  const fetchAdvertisements = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('user_access_token')
      if (!token) return

      const response = await axios.get(
        `${import.meta.env.VITE_API_BASE_URL}/advertisements`,
        { headers: { Authorization: `Bearer ${token}` } }
      )
      
      // Include all advertisements that are ready to use (active, scheduled, or uploaded)
      console.log('All advertisements:', response.data)
      const usableAds = response.data.filter((ad: Advertisement) =>
        ad.status === 'active' || ad.status === 'scheduled' || ad.status === 'uploaded'
      )
      console.log('Usable advertisements:', usableAds)
      setAvailableAds(usableAds)
    } catch (err) {
      setError('Failed to load advertisements')
    } finally {
      setLoading(false)
    }
  }

  const handleAddAdvertisement = () => {
    if (!selectedAdId) return

    // Validate dates for scheduled content
    if (playType === 'scheduled' && scheduledStart && scheduledEnd) {
      const startDate = new Date(scheduledStart)
      const endDate = new Date(scheduledEnd)
      
      if (endDate <= startDate) {
        setValidationError('End time must be after start time')
        return
      }
    }

    const newLink: AdvertisementLink = {
      advertisement_id: parseInt(selectedAdId),
      play_type: playType,
      scheduled_start: playType === 'scheduled' && scheduledStart ? scheduledStart : undefined,
      scheduled_end: playType === 'scheduled' && scheduledEnd ? scheduledEnd : undefined,
      priority: parseInt(priority)
    }

    onAdvertisementsChange([...advertisements, newLink])
    
    // Reset form
    setSelectedAdId('')
    setPlayType('main')
    setScheduledStart('')
    setScheduledEnd('')
    setPriority('1')
    setValidationError(null)
    setShowAddDialog(false)
  }

  const handleRemoveAdvertisement = (index: number) => {
    const newAds = advertisements.filter((_, i) => i !== index)
    onAdvertisementsChange(newAds)
  }

  const getAdvertisementById = (id: number) => {
    return availableAds.find(ad => ad.id === id)
  }

  const formatFileSize = (bytes?: number) => {
    if (!bytes) return 'Unknown'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  const formatDateTime = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleString()
  }

  const getPlayTypeColor = (playType: string) => {
    return playType === 'main' 
      ? 'bg-blue-500/10 text-blue-500 border-blue-500/20'
      : 'bg-green-500/10 text-green-500 border-green-500/20'
  }

  const getPlayTypeIcon = (playType: string) => {
    return playType === 'main' ? <Play className="w-3 h-3" /> : <Calendar className="w-3 h-3" />
  }

  if (loading) {
    return (
      <div className="text-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading advertisements...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-500 mb-4">{error}</p>
        <Button onClick={fetchAdvertisements} variant="outline">
          Try Again
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-lg font-semibold">Advertisement Schedule</h3>
          <p className="text-muted-foreground">
            Link advertisements to your campaign and set playback schedules.
          </p>
        </div>
        
        <Dialog open={showAddDialog} onOpenChange={setShowAddDialog}>
          <DialogTrigger asChild>
            <Button className="text-white">
              <Plus className="w-4 h-4 mr-2" />
              Add Advertisement
            </Button>
          </DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Add Advertisement to Campaign</DialogTitle>
              <DialogDescription>
                Select an advertisement and configure how it should be played on devices.
              </DialogDescription>
            </DialogHeader>

            <div className="space-y-4">
              <div className="space-y-2">
                <Label>Advertisement</Label>
                <Select value={selectedAdId} onValueChange={setSelectedAdId}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select an advertisement" />
                  </SelectTrigger>
                  <SelectContent>
                    {availableAds
                      .filter(ad => !advertisements.some(link => link.advertisement_id === ad.id))
                      .map((ad) => (
                        <SelectItem key={ad.id} value={ad.id.toString()}>
                          <div className="flex items-center gap-2">
                            <FileVideo className="w-4 h-4" />
                            <span>{ad.title}</span>
                            <Badge variant="outline" className="ml-auto">
                              {ad.duration}
                            </Badge>
                          </div>
                        </SelectItem>
                      ))}
                  </SelectContent>
                </Select>
              </div>

              <div className="space-y-2">
                <Label>Play Type</Label>
                <Select value={playType} onValueChange={setPlayType}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="main">
                      <div className="flex items-center gap-2">
                        <Play className="w-4 h-4" />
                        Main Content (Continuous)
                      </div>
                    </SelectItem>
                    <SelectItem value="scheduled">
                      <div className="flex items-center gap-2">
                        <Calendar className="w-4 h-4" />
                        Scheduled Content (Time-specific)
                      </div>
                    </SelectItem>
                  </SelectContent>
                </Select>
              </div>

              {playType === 'scheduled' && (
                <>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Start Time</Label>
                      <Input
                        type="datetime-local"
                        value={scheduledStart}
                        onChange={(e) => {
                          setScheduledStart(e.target.value)
                          setValidationError(null) // Clear error on change
                        }}
                      />
                    </div>
                    <div className="space-y-2">
                      <Label>End Time</Label>
                      <Input
                        type="datetime-local"
                        value={scheduledEnd}
                        min={scheduledStart || undefined} // Prevent selecting before start time
                        onChange={(e) => {
                          const newEndTime = e.target.value
                          
                          // Validate end time is after start time
                          if (scheduledStart && newEndTime) {
                            const startDate = new Date(scheduledStart)
                            const endDate = new Date(newEndTime)
                            
                            if (endDate <= startDate) {
                              setValidationError('End time must be after start time')
                              return // Don't update if invalid
                            }
                          }
                          
                          setValidationError(null) // Clear error if valid
                          setScheduledEnd(newEndTime)
                        }}
                      />
                    </div>
                  </div>
                  
                  {/* Show validation error */}
                  {validationError && (
                    <div className="p-3 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded-md">
                      <p className="text-red-600 dark:text-red-400 text-sm">{validationError}</p>
                    </div>
                  )}
                </>
              )}

              <div className="space-y-2">
                <Label>Priority</Label>
                <Select value={priority} onValueChange={setPriority}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="1">High Priority (1)</SelectItem>
                    <SelectItem value="2">Medium Priority (2)</SelectItem>
                    <SelectItem value="3">Low Priority (3)</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>

            <div className="flex justify-end gap-2 mt-6">
              <Button variant="outline" onClick={() => setShowAddDialog(false)}>
                Cancel
              </Button>
              <Button 
                onClick={handleAddAdvertisement}
                disabled={!selectedAdId || !!validationError}
                className="text-white"
              >
                Add to Campaign
              </Button>
            </div>
          </DialogContent>
        </Dialog>
      </div>

      {/* Advertisement List */}
      {advertisements.length === 0 ? (
        <Card>
          <CardContent className="text-center py-12">
            <FileVideo className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
            <h3 className="text-lg font-semibold mb-2">No Advertisements Added</h3>
            <p className="text-muted-foreground mb-4">
              Add advertisements to your campaign to start deploying content to devices.
            </p>
            <Button 
            onClick={() => setShowAddDialog(true)}
            className="text-white"
              >
              <Plus className="w-4 h-4 mr-2" />
              Add First Advertisement
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {advertisements.map((adLink, index) => {
            const advertisement = getAdvertisementById(adLink.advertisement_id)
            if (!advertisement) return null

            return (
              <Card key={index}>
                <CardContent className="p-4">
                  <div className="flex items-start justify-between">
                    <div className="flex items-start gap-4 flex-1">
                      <div className="w-16 h-16 bg-muted rounded-lg flex items-center justify-center">
                        <FileVideo className="w-8 h-8 text-muted-foreground" />
                      </div>
                      
                      <div className="space-y-2 flex-1">
                        <div className="flex items-center gap-2">
                          <h4 className="font-medium">{advertisement.title}</h4>
                          <Badge className={`${getPlayTypeColor(adLink.play_type)} border flex items-center gap-1`}>
                            {getPlayTypeIcon(adLink.play_type)}
                            {adLink.play_type}
                          </Badge>
                          <Badge variant="outline">
                            Priority {adLink.priority}
                          </Badge>
                        </div>
                        
                        <p className="text-sm text-muted-foreground">
                          {advertisement.description || 'No description'}
                        </p>
                        
                        <div className="flex items-center gap-4 text-xs text-muted-foreground">
                          <span>Duration: {advertisement.duration}</span>
                          <span>Size: {formatFileSize(advertisement.file_size)}</span>
                          <span>Resolution: {advertisement.resolution}</span>
                        </div>
                        
                        {adLink.play_type === 'scheduled' && (
                          <div className="flex items-center gap-4 text-xs">
                            <div className="flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              <span>Start: {formatDateTime(adLink.scheduled_start)}</span>
                            </div>
                            <div className="flex items-center gap-1">
                              <Clock className="w-3 h-3" />
                              <span>End: {formatDateTime(adLink.scheduled_end)}</span>
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <Button size="sm" variant="outline">
                        <Edit className="w-3 h-3" />
                      </Button>
                      <Button 
                        size="sm" 
                        variant="outline"
                        onClick={() => handleRemoveAdvertisement(index)}
                        className="text-red-500 hover:text-red-600"
                      >
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            )
          })}
        </div>
      )}

      {/* Summary */}
      {advertisements.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Campaign Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div className="flex justify-between">
                <span className="text-muted-foreground">Total Advertisements:</span>
                <span className="font-medium">{advertisements.length}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Main Content:</span>
                <span className="font-medium">
                  {advertisements.filter(ad => ad.play_type === 'main').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">Scheduled Content:</span>
                <span className="font-medium">
                  {advertisements.filter(ad => ad.play_type === 'scheduled').length}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-muted-foreground">High Priority:</span>
                <span className="font-medium">
                  {advertisements.filter(ad => ad.priority === 1).length}
                </span>
              </div>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  )
}

export default AdvertisementScheduler
