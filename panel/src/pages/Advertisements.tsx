import { useState } from 'react'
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
  Database
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import Layout from '@/components/Layout'
import AddAdvertisementModal from '@/components/AddAdvertisementModal'



// Mock advertisement data
const mockAdvertisements = [
  {
    id: 1,
    title: "Summer Sale Campaign",
    description: "Promotional video for summer collection",
    duration: "00:30",
    resolution: "8K",
    status: "active",
    createdAt: "2024-01-15",
    scheduledStart: "2024-01-20",
    scheduledEnd: "2024-02-20",
    thumbnail: "/api/placeholder/300/200",
    fileSize: "2.1 GB"
  },
  {
    id: 2,
    title: "New Product Launch",
    description: "Introduction video for latest product line",
    duration: "01:15",
    resolution: "8K",
    status: "scheduled",
    createdAt: "2024-01-10",
    scheduledStart: "2024-02-01",
    scheduledEnd: "2024-03-01",
    thumbnail: "/api/placeholder/300/200",
    fileSize: "4.8 GB"
  },
  {
    id: 3,
    title: "Brand Awareness",
    description: "Corporate branding advertisement",
    duration: "00:45",
    resolution: "8K",
    status: "paused",
    createdAt: "2024-01-05",
    scheduledStart: "2024-01-10",
    scheduledEnd: "2024-12-31",
    thumbnail: "/api/placeholder/300/200",
    fileSize: "3.2 GB"
  }
]

const Advertisements = () => {
  const [advertisements] = useState(mockAdvertisements)
  const [searchTerm, setSearchTerm] = useState('')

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
    ad.description.toLowerCase().includes(searchTerm.toLowerCase())
  )

  return (
    <Layout
      title="Advertisement Management"
      searchPlaceholder="Search advertisements..."
      searchValue={searchTerm}
      onSearch={setSearchTerm}
      headerActions={
        <AddAdvertisementModal>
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

            {/* Advertisements Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredAdvertisements.map((ad) => (
                <div key={ad.id} className="bg-card rounded-xl shadow-sm border border-border overflow-hidden">
                  {/* Thumbnail */}
                  <div className="relative h-48 bg-muted">
                    <img 
                      src={ad.thumbnail} 
                      alt={ad.title}
                      className="w-full h-full object-cover"
                    />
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
                        Created: {ad.createdAt}
                      </div>
                      <div className="flex items-center">
                        <Clock className="w-3 h-3 mr-1" />
                        Schedule: {ad.scheduledStart} - {ad.scheduledEnd}
                      </div>
                      <div className="flex items-center">
                        <Database className="w-3 h-3 mr-1" />
                        Size: {ad.fileSize}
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
            </div>

            {filteredAdvertisements.length === 0 && (
              <div className="text-center py-12">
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
    </Layout>
  )
}

export default Advertisements
