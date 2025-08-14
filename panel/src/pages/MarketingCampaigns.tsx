import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/button'
import {
  Plus,
  Play,
  Pause,
  Edit,
  Trash2,
  Eye,
  Calendar,
  Users,
  Target,
  Activity,
  BarChart3,
  Clock
} from 'lucide-react'
import { Badge } from '@/components/ui/badge'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import Layout from '@/components/Layout'
import CampaignWizard from '@/components/CampaignWizard'
import CampaignDetailModal from '@/components/CampaignDetailModal'
import axios from 'axios'

// Campaign interface
interface Campaign {
  id: number
  name: string
  description?: string
  status: string
  start_date?: string
  end_date?: string
  created_at: string
  updated_at: string
}

const MarketingCampaigns = () => {
  const navigate = useNavigate()
  const [campaigns, setCampaigns] = useState<Campaign[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')
  const [selectedCampaign, setSelectedCampaign] = useState<Campaign | null>(null)

  // Fetch campaigns from backend
  const fetchCampaigns = async () => {
    try {
      setLoading(true)
      setError(null)
      const token = localStorage.getItem('user_access_token')
      if (!token) {
        navigate('/login')
        return
      }

      const response = await axios.get(`${import.meta.env.VITE_API_BASE_URL}/campaigns`, {
        headers: { Authorization: `Bearer ${token}` }
      })
      setCampaigns(response.data)
    } catch (error: any) {
      console.error('Failed to fetch campaigns:', error)
      if (error.response?.status === 401) {
        localStorage.removeItem('user_access_token')
        localStorage.removeItem('user_refresh_token')
        navigate('/login')
      } else {
        setError('Failed to load campaigns. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchCampaigns()
  }, [])

  // Delete campaign
  const handleDeleteCampaign = async (campaignId: number, campaignName: string) => {
    if (!confirm(`Are you sure you want to delete "${campaignName}"? This will also delete all associated advertisements and device deployments. This action cannot be undone.`)) {
      return
    }

    try {
      const token = localStorage.getItem('user_access_token')
      if (!token) {
        navigate('/login')
        return
      }

      await axios.delete(`${import.meta.env.VITE_API_BASE_URL}/campaigns/${campaignId}`, {
        headers: { Authorization: `Bearer ${token}` }
      })

      // Remove from local state
      setCampaigns(prev => prev.filter(campaign => campaign.id !== campaignId))

      // Show success message (you can replace with a toast notification)
      alert('Campaign deleted successfully!')

    } catch (error: any) {
      console.error('Failed to delete campaign:', error)
      if (error.response?.status === 401) {
        localStorage.removeItem('user_access_token')
        localStorage.removeItem('user_refresh_token')
        navigate('/login')
      } else {
        const errorMessage = error.response?.data?.detail || 'Failed to delete campaign'
        alert(`Error: ${errorMessage}`)
      }
    }
  }

  // Helper function to format date
  const formatDate = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    })
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'active':
        return 'bg-green-500/10 text-green-500 border-green-500/20'
      case 'draft':
        return 'bg-gray-500/10 text-gray-500 border-gray-500/20'
      case 'paused':
        return 'bg-orange-500/10 text-orange-500 border-orange-500/20'
      case 'completed':
        return 'bg-blue-500/10 text-blue-500 border-blue-500/20'
      case 'failed':
        return 'bg-red-500/10 text-red-500 border-red-500/20'
      default:
        return 'bg-gray-500/10 text-gray-500 border-gray-500/20'
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'active':
        return <Play className="w-3 h-3" />
      case 'paused':
        return <Pause className="w-3 h-3" />
      case 'completed':
        return <BarChart3 className="w-3 h-3" />
      case 'failed':
        return <Target className="w-3 h-3" />
      default:
        return <Clock className="w-3 h-3" />
    }
  }

  const filteredCampaigns = campaigns.filter(campaign =>
    campaign.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    (campaign.description && campaign.description.toLowerCase().includes(searchTerm.toLowerCase()))
  )

  const handleCampaignCreated = (newCampaign: Campaign) => {
    setCampaigns(prev => [newCampaign, ...prev])
  }

  return (
    <Layout
      title="Marketing Campaigns"
      searchPlaceholder="Search campaigns..."
      searchValue={searchTerm}
      onSearch={setSearchTerm}
      headerActions={
        <CampaignWizard onCampaignCreated={handleCampaignCreated}>
          <Button className="text-white">
            <Plus className="w-4 h-4 mr-2" />
            Create Campaign
          </Button>
        </CampaignWizard>
      }
    >
      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Total Campaigns</CardTitle>
            <Target className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{campaigns.length}</div>
            <p className="text-xs text-muted-foreground">
              {filteredCampaigns.length !== campaigns.length && `${filteredCampaigns.length} shown`}
            </p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Active</CardTitle>
            <Play className="h-4 w-4 text-green-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-green-500">
              {campaigns.filter(c => c.status === 'active').length}
            </div>
            <p className="text-xs text-muted-foreground">Currently running</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Draft</CardTitle>
            <Edit className="h-4 w-4 text-gray-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-gray-500">
              {campaigns.filter(c => c.status === 'draft').length}
            </div>
            <p className="text-xs text-muted-foreground">Ready to deploy</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">Completed</CardTitle>
            <BarChart3 className="h-4 w-4 text-blue-500" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold text-blue-500">
              {campaigns.filter(c => c.status === 'completed').length}
            </div>
            <p className="text-xs text-muted-foreground">Finished campaigns</p>
          </CardContent>
        </Card>
      </div>

      {/* Loading State */}
      {loading && (
        <div className="text-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
          <p className="text-muted-foreground">Loading campaigns...</p>
        </div>
      )}

      {/* Error State */}
      {error && !loading && (
        <div className="text-center py-12">
          <div className="text-red-500 mb-4">
            <Target className="w-12 h-12 mx-auto mb-2" />
          </div>
          <h3 className="text-lg font-semibold text-card-foreground mb-2">Error Loading Campaigns</h3>
          <p className="text-muted-foreground mb-4">{error}</p>
          <Button onClick={fetchCampaigns} variant="outline">
            Try Again
          </Button>
        </div>
      )}

      {/* Campaigns Grid */}
      {!loading && !error && (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredCampaigns.map((campaign) => (
            <Card key={campaign.id} className="hover:shadow-md transition-shadow">
              <CardHeader className="pb-3">
                <div className="flex items-start justify-between">
                  <div className="space-y-1 flex-1">
                    <CardTitle className="text-lg">{campaign.name}</CardTitle>
                    <CardDescription className="line-clamp-2">
                      {campaign.description || 'No description provided'}
                    </CardDescription>
                  </div>
                  <Badge className={`${getStatusColor(campaign.status)} border flex items-center gap-1`}>
                    {getStatusIcon(campaign.status)}
                    {campaign.status}
                  </Badge>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2 text-sm">
                  <div className="flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-muted-foreground" />
                    <span className="text-muted-foreground">Start:</span>
                    <span>{formatDate(campaign.start_date)}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-muted-foreground" />
                    <span className="text-muted-foreground">End:</span>
                    <span>{formatDate(campaign.end_date)}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    <Clock className="w-4 h-4 text-muted-foreground" />
                    <span className="text-muted-foreground">Created:</span>
                    <span>{formatDate(campaign.created_at)}</span>
                  </div>
                </div>

                {/* Actions */}
                <div className="flex justify-between items-center pt-2">
                  <div className="flex space-x-2">
                    <Button 
                      size="sm" 
                      variant="outline"
                      onClick={() => setSelectedCampaign(campaign)}
                    >
                      <Eye className="w-3 h-3 mr-1" />
                      View
                    </Button>
                    <Button size="sm" variant="outline">
                      <Edit className="w-3 h-3 mr-1" />
                      Edit
                    </Button>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    className="text-red-500 hover:text-red-600"
                    onClick={() => handleDeleteCampaign(campaign.id, campaign.name)}
                  >
                    <Trash2 className="w-3 h-3" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}

          {filteredCampaigns.length === 0 && (
            <div className="col-span-full text-center py-12">
              <Target className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-card-foreground mb-2">No campaigns found</h3>
              <p className="text-muted-foreground mb-4">
                {searchTerm ? 'Try adjusting your search terms' : 'Get started by creating your first marketing campaign'}
              </p>
              {!searchTerm && (
                <CampaignWizard onCampaignCreated={handleCampaignCreated}>
                  <Button className="text-white">
                    <Plus className="w-4 h-4 mr-2" />
                    Create Campaign
                  </Button>
                </CampaignWizard>
              )}
            </div>
          )}
        </div>
      )}

      {/* Campaign Detail Modal */}
      {selectedCampaign && (
        <CampaignDetailModal
          campaign={selectedCampaign}
          open={!!selectedCampaign}
          onClose={() => setSelectedCampaign(null)}
          onCampaignUpdated={fetchCampaigns}
        />
      )}
    </Layout>
  )
}

export default MarketingCampaigns
