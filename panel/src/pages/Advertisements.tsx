import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import {
  Plus,
  Play,
  Pause,
  Edit,
  Trash2,
  Eye,
  Calendar,
  Clock,
  FileVideo,
  Database,
  ExternalLink
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import Layout from '@/components/Layout'
import AddAdvertisementModal from '@/components/AddAdvertisementModal'
import axios from 'axios'

// Advertisement interface
interface Advertisement {
  id: number
  title: string
  description?: string
  category?: string
  priority: string
  tags?: string
  google_drive_file_id: string
  public_share_link: string
  file_size?: number
  duration?: string
  resolution: string
  scheduled_start?: string
  scheduled_end?: string
  status: string
  created_at: string
  updated_at: string
}

// Mock advertisement data (fallback)
const mockAdvertisements: Advertisement[] = [
  {
    id: 1,
    title: "Summer Sale Campaign",
    description: "Promotional video for summer collection",
    category: "retail",
    priority: "high",
    tags: "summer,sale,promotion",
    google_drive_file_id: "mock-file-id-1",
    public_share_link: "https://drive.google.com/uc?export=download&id=mock-file-id-1",
    file_size: 2147483648, // 2.1 GB in bytes
    duration: "00:30",
    resolution: "8K",
    scheduled_start: "2024-01-20T00:00:00Z",
    scheduled_end: "2024-02-20T23:59:59Z",
    status: "active",
    created_at: "2024-01-15T10:00:00Z",
    updated_at: "2024-01-15T10:00:00Z"
  },
  {
    id: 2,
    title: "New Product Launch",
    description: "Introduction video for latest product line",
    category: "technology",
    priority: "medium",
    tags: "product,launch,new",
    google_drive_file_id: "mock-file-id-2",
    public_share_link: "https://drive.google.com/uc?export=download&id=mock-file-id-2",
    file_size: 5153960755, // 4.8 GB in bytes
    duration: "01:15",
    resolution: "8K",
    scheduled_start: "2024-02-01T00:00:00Z",
    scheduled_end: "2024-03-01T23:59:59Z",
    status: "scheduled",
    created_at: "2024-01-10T10:00:00Z",
    updated_at: "2024-01-10T10:00:00Z"
  },
  {
    id: 3,
    title: "Brand Awareness",
    description: "Corporate branding advertisement",
    category: "other",
    priority: "low",
    tags: "brand,awareness,corporate",
    google_drive_file_id: "mock-file-id-3",
    public_share_link: "https://drive.google.com/uc?export=download&id=mock-file-id-3",
    file_size: 3435973837, // 3.2 GB in bytes
    duration: "00:45",
    resolution: "8K",
    scheduled_start: "2024-01-10T00:00:00Z",
    scheduled_end: "2024-12-31T23:59:59Z",
    status: "paused",
    created_at: "2024-01-05T10:00:00Z",
    updated_at: "2024-01-05T10:00:00Z"
  }
]

const Advertisements = () => {
  const [advertisements, setAdvertisements] = useState<Advertisement[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')

  // Fetch advertisements from backend
  const fetchAdvertisements = async () => {
    try {
      setLoading(true)
      setError(null)
      const token = localStorage.getItem('user_access_token')
      const response = await axios.get(`${import.meta.env.VITE_API_BASE_URL}/advertisements`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      setAdvertisements(response.data)
    } catch (error: any) {
      console.error('Failed to fetch advertisements:', error)
      setError('Failed to load advertisements')
      // Use mock data as fallback
      setAdvertisements(mockAdvertisements as Advertisement[])
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchAdvertisements()
  }, [])

  // Helper function to format file size
  const formatFileSize = (bytes?: number) => {
    if (!bytes) return 'Unknown'
    const k = 1024
    const sizes = ['Bytes', 'KB', 'MB', 'GB']
    const i = Math.floor(Math.log(bytes) / Math.log(k))
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i]
  }

  // Helper function to format date
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleDateString()
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'bg-green-500/10 text-green-500 border-green-500/20'
      case 'scheduled':
        return 'bg-blue-500/10 text-blue-500 border-blue-500/20'
      case 'paused':
        return 'bg-orange-500/10 text-orange-500 border-orange-500/20'
      default:
        return 'bg-gray-500/10 text-gray-500 border-gray-500/20'
    }
  }

  const filteredAdvertisements = advertisements.filter(ad =>
    ad.title.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (ad.description && ad.description.toLowerCase().includes(searchTerm.toLowerCase()))
  )

  return (
    <Layout
      title="Advertisement Management"
      searchPlaceholder="Search advertisements..."
      searchValue={searchTerm}
      onSearch={setSearchTerm}
      headerActions={
        <AddAdvertisementModal onUploadSuccess={fetchAdvertisements}>
          <Button className="text-white">
            <Plus className="w-4 h-4 mr-2" />
            Upload Advertisement
          </Button>
        </AddAdvertisementModal>
      }
    >
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Total Ads</p>
                    <p className="text-2xl font-bold text-card-foreground">{advertisements.length}</p>
                  </div>
                  <div className="w-12 h-12 bg-blue-500/10 rounded-lg flex items-center justify-center">
                    <FileVideo className="w-6 h-6 text-blue-500" />
                  </div>
                </div>
              </div>

              <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Active</p>
                    <p className="text-2xl font-bold text-green-500">
                      {advertisements.filter(ad => ad.status === 'active').length}
                    </p>
                  </div>
                  <div className="w-12 h-12 bg-green-500/10 rounded-lg flex items-center justify-center">
                    <Play className="w-6 h-6 text-green-500" />
                  </div>
                </div>
              </div>

              <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Scheduled</p>
                    <p className="text-2xl font-bold text-blue-500">
                      {advertisements.filter(ad => ad.status === 'scheduled').length}
                    </p>
                  </div>
                  <div className="w-12 h-12 bg-blue-500/10 rounded-lg flex items-center justify-center">
                    <Calendar className="w-6 h-6 text-blue-500" />
                  </div>
                </div>
              </div>

              <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Total Storage</p>
                    <p className="text-2xl font-bold text-primary">10.1 GB</p>
                  </div>
                  <div className="w-12 h-12 bg-primary/10 rounded-lg flex items-center justify-center">
                    <Database className="w-6 h-6 text-primary" />
                  </div>
                </div>
              </div>
            </div>

            {/* Page Header */}
            <div className="mb-6">
              <h2 className="text-2xl font-bold text-card-foreground">Advertisements</h2>
            </div>

            {/* Loading State */}
            {loading && (
              <div className="text-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
                <p className="text-muted-foreground">Loading advertisements...</p>
              </div>
            )}

            {/* Error State */}
            {error && !loading && (
              <div className="text-center py-12">
                <div className="text-red-500 mb-4">
                  <FileVideo className="w-12 h-12 mx-auto mb-2" />
                </div>
                <h3 className="text-lg font-semibold text-card-foreground mb-2">Error Loading Advertisements</h3>
                <p className="text-muted-foreground mb-4">{error}</p>
                <Button onClick={fetchAdvertisements} variant="outline">
                  Try Again
                </Button>
              </div>
            )}

            {/* Advertisements Grid */}
            {!loading && !error && (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredAdvertisements.map((ad) => (
                <div key={ad.id} className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
                  {/* Thumbnail */}
                  <div className="relative h-48 bg-muted flex items-center justify-center">
                    <FileVideo className="w-16 h-16 text-muted-foreground" />
                    <div className="absolute top-2 right-2">
                      <Badge className={`${getStatusColor(ad.status)} border`}>
                        {ad.status}
                      </Badge>
                    </div>
                    <div className="absolute bottom-2 left-2 bg-black/70 text-white px-2 py-1 rounded text-xs">
                      {ad.duration}
                    </div>
                    <div className="absolute bottom-2 right-2 bg-black/70 text-white px-2 py-1 rounded text-xs">
                      {ad.resolution}
                    </div>
                  </div>

                  {/* Content */}
                  <div className="p-4">
                    <h3 className="font-semibold text-card-foreground mb-2">{ad.title}</h3>
                    <p className="text-sm text-muted-foreground mb-3 line-clamp-2">{ad.description}</p>
                    
                    <div className="space-y-2 text-xs text-muted-foreground mb-4">
                      <div className="flex items-center">
                        <Calendar className="w-3 h-3 mr-1" />
                        Created: {formatDate(ad.created_at)}
                      </div>
                      <div className="flex items-center">
                        <Clock className="w-3 h-3 mr-1" />
                        Schedule: {formatDate(ad.scheduled_start)} - {formatDate(ad.scheduled_end)}
                      </div>
                      <div className="flex items-center">
                        <Database className="w-3 h-3 mr-1" />
                        Size: {formatFileSize(ad.file_size)}
                      </div>
                      <div className="flex items-center">
                        <ExternalLink className="w-3 h-3 mr-1" />
                        <a
                          href={ad.public_share_link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-blue-500 hover:text-blue-600 text-xs"
                        >
                          View on Google Drive
                        </a>
                      </div>
                    </div>

                    {/* Actions */}
                    <div className="flex justify-between items-center">
                      <div className="flex space-x-2">
                        <Button size="sm" variant="outline">
                          <Eye className="w-3 h-3" />
                        </Button>
                        <Button size="sm" variant="outline">
                          <Edit className="w-3 h-3" />
                        </Button>
                        <Button size="sm" variant="outline">
                          {ad.status === 'active' ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                        </Button>
                      </div>
                      <Button size="sm" variant="outline" className="text-red-500 hover:text-red-600">
                        <Trash2 className="w-3 h-3" />
                      </Button>
                    </div>
                  </div>
                </div>
              ))}

                {filteredAdvertisements.length === 0 && (
                  <div className="col-span-full text-center py-12">
                    <FileVideo className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-card-foreground mb-2">No advertisements found</h3>
                    <p className="text-muted-foreground mb-4">
                      {searchTerm ? 'Try adjusting your search terms' : 'Get started by uploading your first advertisement'}
                    </p>
                    {!searchTerm && (
                      <AddAdvertisementModal>
                        <Button className="text-white">
                          <Plus className="w-4 h-4 mr-2" />
                          Upload Advertisement
                        </Button>
                      </AddAdvertisementModal>
                    )}
                  </div>
                )}
              </div>
            )}
    </Layout>
  )
}

export default Advertisements
