import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs'
import {
  Target,
  Users,
  FileVideo,
  Activity,
  Calendar,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle,
  Loader,
  Play,
  Pause
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import { Progress } from '@/components/ui/progress'
import axios from 'axios'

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

interface CampaignDetail {
  id: number
  name: string
  description?: string
  status: string
  start_date?: string
  end_date?: string
  created_at: string
  updated_at: string
  advertisements: Array<{
    id: number
    title: string
    play_type: string
    scheduled_start?: string
    scheduled_end?: string
    priority: number
  }>
  devices: Array<{
    device_id: number
    device_name: string
    deployment_status: string
    deployed_at?: string
    last_response?: string
  }>
  deployment_stats: {
    pending: number
    deployed: number
    failed: number
    acknowledged: number
  }
}

interface DeviceResponse {
  id: number
  device_id: number
  device_name: string
  command_type: string
  response_data: any
  timestamp: string
}

interface CampaignDetailModalProps {
  campaign: Campaign
  open: boolean
  onClose: () => void
  onCampaignUpdated: () => void
}

const CampaignDetailModal = ({ campaign, open, onClose, onCampaignUpdated }: CampaignDetailModalProps) => {
  const [campaignDetail, setCampaignDetail] = useState<CampaignDetail | null>(null)
  const [deviceResponses, setDeviceResponses] = useState<DeviceResponse[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (open && campaign) {
      fetchCampaignDetail()
      fetchDeviceResponses()
    }
  }, [open, campaign])

  const fetchCampaignDetail = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('user_access_token')
      if (!token) return

      const response = await axios.get(
        `${import.meta.env.VITE_API_BASE_URL}/campaigns/${campaign.id}`,
        { headers: { Authorization: `Bearer ${token}` } }
      )
      setCampaignDetail(response.data)
    } catch (err) {
      setError('Failed to load campaign details')
    } finally {
      setLoading(false)
    }
  }

  const fetchDeviceResponses = async () => {
    try {
      const token = localStorage.getItem('user_access_token')
      if (!token) return

      const response = await axios.get(
        `${import.meta.env.VITE_API_BASE_URL}/campaigns/${campaign.id}/responses`,
        { headers: { Authorization: `Bearer ${token}` } }
      )
      setDeviceResponses(response.data)
    } catch (err) {
      console.error('Failed to load device responses:', err)
    }
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'pending':
        return <Loader className="w-4 h-4 text-orange-500 animate-spin" />
      case 'deployed':
        return <CheckCircle className="w-4 h-4 text-blue-500" />
      case 'acknowledged':
        return <CheckCircle className="w-4 h-4 text-green-500" />
      case 'failed':
        return <XCircle className="w-4 h-4 text-red-500" />
      default:
        return <AlertCircle className="w-4 h-4 text-gray-500" />
    }
  }

  const getStatusColor = (status: string) => {
    switch (status) {
      case 'pending':
        return 'bg-orange-500/10 text-orange-500 border-orange-500/20'
      case 'deployed':
        return 'bg-blue-500/10 text-blue-500 border-blue-500/20'
      case 'acknowledged':
        return 'bg-green-500/10 text-green-500 border-green-500/20'
      case 'failed':
        return 'bg-red-500/10 text-red-500 border-red-500/20'
      default:
        return 'bg-gray-500/10 text-gray-500 border-gray-500/20'
    }
  }

  const formatDateTime = (dateString?: string) => {
    if (!dateString) return 'Not set'
    return new Date(dateString).toLocaleString()
  }

  const calculateProgress = () => {
    if (!campaignDetail) return 0
    const total = campaignDetail.devices.length
    if (total === 0) return 0
    const completed = campaignDetail.deployment_stats.acknowledged + campaignDetail.deployment_stats.failed
    return (completed / total) * 100
  }

  if (loading) {
    return (
      <Dialog open={open} onOpenChange={onClose}>
        <DialogContent className="max-w-7xl max-h-[90vh] overflow-y-auto scrollbar-hide">
          <div className="text-center py-12">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
            <p className="text-muted-foreground">Loading campaign details...</p>
          </div>
        </DialogContent>
      </Dialog>
    )
  }

  if (error || !campaignDetail) {
    return (
      <Dialog open={open} onOpenChange={onClose}>
        <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto">
          <div className="text-center py-12">
            <p className="text-red-500 mb-4">{error || 'Campaign not found'}</p>
            <Button onClick={fetchCampaignDetail} variant="outline">
              Try Again
            </Button>
          </div>
        </DialogContent>
      </Dialog>
    )
  }

  return (
    <Dialog open={open} onOpenChange={onClose}>
      <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Target className="w-5 h-5" />
            {campaignDetail.name}
          </DialogTitle>
          <DialogDescription>
            {campaignDetail.description || 'Marketing campaign details and deployment status'}
          </DialogDescription>
        </DialogHeader>

        {/* Campaign Status Overview */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 mb-8 max-w-4xl mx-auto">
          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Status</p>
                  <p className="text-2xl font-bold capitalize text-card-foreground">{campaignDetail.status}</p>
                </div>
                <div className="w-12 h-12 bg-green-500/10 rounded-lg flex items-center justify-center">
                  {campaignDetail.status === 'active' ? <Play className="w-6 h-6 text-green-500" /> : <Pause className="w-6 h-6 text-gray-500" />}
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Devices</p>
                  <p className="text-2xl font-bold text-card-foreground">{campaignDetail.devices.length}</p>
                </div>
                <div className="w-12 h-12 bg-blue-500/10 rounded-lg flex items-center justify-center">
                  <Users className="w-6 h-6 text-blue-500" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Advertisements</p>
                  <p className="text-2xl font-bold text-card-foreground">{campaignDetail.advertisements.length}</p>
                </div>
                <div className="w-12 h-12 bg-purple-500/10 rounded-lg flex items-center justify-center">
                  <FileVideo className="w-6 h-6 text-purple-500" />
                </div>
              </div>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-6">
              <div className="flex items-center justify-between">
                <div className="space-y-1">
                  <p className="text-sm font-medium text-muted-foreground">Progress</p>
                  <p className="text-2xl font-bold text-card-foreground">{Math.round(calculateProgress())}%</p>
                </div>
                <div className="w-12 h-12 bg-orange-500/10 rounded-lg flex items-center justify-center">
                  <Activity className="w-6 h-6 text-orange-500" />
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Deployment Progress */}
        <Card className="mb-6">
          <CardHeader>
            <CardTitle className="text-base">Deployment Progress</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <Progress value={calculateProgress()} className="w-full" />
              <div className="grid grid-cols-4 gap-4 text-sm">
                <div className="text-center">
                  <div className="font-semibold text-orange-500">{campaignDetail.deployment_stats.pending}</div>
                  <div className="text-muted-foreground">Pending</div>
                </div>
                <div className="text-center">
                  <div className="font-semibold text-blue-500">{campaignDetail.deployment_stats.deployed}</div>
                  <div className="text-muted-foreground">Deployed</div>
                </div>
                <div className="text-center">
                  <div className="font-semibold text-green-500">{campaignDetail.deployment_stats.acknowledged}</div>
                  <div className="text-muted-foreground">Acknowledged</div>
                </div>
                <div className="text-center">
                  <div className="font-semibold text-red-500">{campaignDetail.deployment_stats.failed}</div>
                  <div className="text-muted-foreground">Failed</div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        <Tabs defaultValue="devices" className="w-full">
          <TabsList className="grid w-full grid-cols-3 gap-2 bg-transparent border-0 mb-6">
            <TabsTrigger value="devices">Devices</TabsTrigger>
            <TabsTrigger value="advertisements">Advertisements</TabsTrigger>
            <TabsTrigger value="responses">Device Responses</TabsTrigger>
          </TabsList>

          <TabsContent value="devices" className="space-y-4 mt-0">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {campaignDetail.devices.map((device) => (
                <Card key={device.device_id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="space-y-2 flex-1">
                        <h4 className="font-medium">{device.device_name}</h4>
                        <div className="flex items-center gap-2">
                          {getStatusIcon(device.deployment_status)}
                          <Badge className={`${getStatusColor(device.deployment_status)} border`}>
                            {device.deployment_status}
                          </Badge>
                        </div>
                        {device.deployed_at && (
                          <p className="text-xs text-muted-foreground">
                            Deployed: {formatDateTime(device.deployed_at)}
                          </p>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="advertisements" className="space-y-4 mt-0">
            <div className="space-y-4">
              {campaignDetail.advertisements.map((ad) => (
                <Card key={ad.id}>
                  <CardContent className="p-4">
                    <div className="flex items-start justify-between">
                      <div className="space-y-2 flex-1">
                        <div className="flex items-center gap-2">
                          <h4 className="font-medium">{ad.title}</h4>
                          <Badge variant={ad.play_type === 'main' ? 'default' : 'secondary'}>
                            {ad.play_type}
                          </Badge>
                          <Badge variant="outline">Priority {ad.priority}</Badge>
                        </div>
                        {ad.play_type === 'scheduled' && (
                          <div className="text-sm text-muted-foreground">
                            <div className="flex items-center gap-1">
                              <Calendar className="w-3 h-3" />
                              {formatDateTime(ad.scheduled_start)} - {formatDateTime(ad.scheduled_end)}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          </TabsContent>

          <TabsContent value="responses" className="space-y-4 mt-0">
            {deviceResponses.length === 0 ? (
              <Card>
                <CardContent className="text-center py-8">
                  <Activity className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="text-lg font-semibold mb-2">No Device Responses</h3>
                  <p className="text-muted-foreground">
                    Device responses will appear here once devices acknowledge the campaign commands.
                  </p>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {deviceResponses.map((response) => (
                  <Card key={response.id}>
                    <CardContent className="p-4">
                      <div className="flex items-start justify-between">
                        <div className="space-y-2 flex-1">
                          <div className="flex items-center gap-2">
                            <h4 className="font-medium">{response.device_name}</h4>
                            <Badge variant="outline">{response.command_type}</Badge>
                          </div>
                          <div className="text-sm text-muted-foreground">
                            <Clock className="w-3 h-3 inline mr-1" />
                            {formatDateTime(response.timestamp)}
                          </div>
                          <div className="bg-muted p-2 rounded text-xs font-mono">
                            {JSON.stringify(response.response_data, null, 2)}
                          </div>
                        </div>
                      </div>
                    </CardContent>
                  </Card>
                ))}
              </div>
            )}
          </TabsContent>
        </Tabs>

        <div className="flex justify-end gap-2 mt-6">
          <Button variant="outline" onClick={onClose}>
            Close
          </Button>
          <Button onClick={() => { fetchCampaignDetail(); fetchDeviceResponses(); }}
            className="text-white"
          >
            Refresh
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default CampaignDetailModal
