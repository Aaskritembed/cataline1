import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/button'
import {
  Cpu,
  Wifi,
  Shield,
  Plus,
  Edit,
  Trash2,
  MoreHorizontal,
  MapPin,
  Calendar,
  Hash,
  Activity,
  Bell
} from 'lucide-react'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import Layout from '@/components/Layout'
import AddDeviceModal from '@/components/AddDeviceModal'
import EditDeviceModal from '@/components/EditDeviceModal'
import DeleteDeviceModal from '@/components/DeleteDeviceModal'
import { getDevices, type Device } from '@/lib/deviceApi'



const Devices = () => {
  const navigate = useNavigate()
  const [devices, setDevices] = useState<Device[]>([])
  const [devicesLoading, setDevicesLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')

  const retryFetchDevices = () => {
    setError(null)
    // Trigger re-fetch by updating a dependency or calling the fetch function directly
    const fetchDevices = async () => {
      try {
        const token = localStorage.getItem('user_access_token')
        if (!token) {
          navigate('/login')
          return
        }

        setDevicesLoading(true)
        const userDevices = await getDevices(token)
        setDevices(userDevices)
        setError(null)
      } catch (err: any) {
        console.error('Error fetching devices:', err)
        if (err.response?.status === 401) {
          localStorage.removeItem('user_access_token')
          localStorage.removeItem('user_refresh_token')
          navigate('/login')
        } else {
          setError('Failed to load devices. Please try again.')
        }
      } finally {
        setDevicesLoading(false)
      }
    }

    fetchDevices()
  }

  const handleDeviceUpdated = (updatedDevice: Device) => {
    setDevices(prevDevices =>
      prevDevices.map(device =>
        device.id === updatedDevice.id ? updatedDevice : device
      )
    )
  }

  const handleDeviceDeleted = (deviceId: number) => {
    setDevices(prevDevices =>
      prevDevices.filter(device => device.id !== deviceId)
    )
  }

  const handleDeviceAdded = (newDevice: Device) => {
    setDevices(prevDevices => [...prevDevices, newDevice])
  }

  // Fetch devices immediately on component mount
  useEffect(() => {
    const fetchDevices = async () => {
      try {
        const token = localStorage.getItem('user_access_token')
        if (!token) {
          navigate('/login')
          return
        }

        setDevicesLoading(true)
        const userDevices = await getDevices(token)
        setDevices(userDevices)
        setError(null)
      } catch (err: any) {
        console.error('Error fetching devices:', err)
        if (err.response?.status === 401) {
          // Token expired or invalid
          localStorage.removeItem('user_access_token')
          localStorage.removeItem('user_refresh_token')
          navigate('/login')
        } else {
          setError('Failed to load devices. Please try again.')
        }
      } finally {
        setDevicesLoading(false)
      }
    }

    // Fetch devices immediately
    fetchDevices()
  }, [navigate])

  // Filter devices based on search term
  const filteredDevices = devices.filter(device =>
    device.device_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    device.device_id.toLowerCase().includes(searchTerm.toLowerCase()) ||
    device.description.toLowerCase().includes(searchTerm.toLowerCase())
  )

  // Format date for display
  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    })
  }

  // Dashboard-style stats
  const totalDevices = devices.length
  const onlineCount = totalDevices ? Math.floor(totalDevices * 0.8) : 0
  const uptimePercent = totalDevices ? Math.round((onlineCount / totalDevices) * 100) : 0
  const alertsCount = 0
  const securityScore = uptimePercent // simple proxy for now

  return (
    <Layout
      title="Device Management"
      searchPlaceholder="Search devices..."
      searchValue={searchTerm}
      onSearch={setSearchTerm}
      headerActions={
        <AddDeviceModal onDeviceAdded={handleDeviceAdded}>
          <Button className="text-white">
            <Plus className="w-4 h-4 mr-2" />
            Add Device
          </Button>
        </AddDeviceModal>
      }
    >
            {error ? (
              <div className="flex items-center justify-center h-64">
                <div className="text-center">
                  <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                    <Shield className="w-8 h-8 text-red-500" />
                  </div>
                  <h3 className="text-lg font-semibold text-card-foreground mb-2">Error Loading Devices</h3>
                  <p className="text-muted-foreground mb-4">{error}</p>
                  <Button onClick={retryFetchDevices}>
                    Try Again
                  </Button>
                </div>
              </div>
            ) : filteredDevices.length === 0 && !devicesLoading ? (
              <div className="flex items-center justify-center h-64">
                <div className="text-center">
                  <div className="w-16 h-16 bg-muted rounded-full flex items-center justify-center mx-auto mb-4">
                    <Cpu className="w-8 h-8 text-muted-foreground" />
                  </div>
                  <h3 className="text-lg font-semibold text-card-foreground mb-2">
                    {devices.length === 0 ? 'No Devices Found' : 'No Matching Devices'}
                  </h3>
                  <p className="text-muted-foreground mb-4">
                    {devices.length === 0
                      ? 'Get started by adding your first IoT device to the platform.'
                      : 'Try adjusting your search criteria to find the device you\'re looking for.'
                    }
                  </p>
                  {devices.length === 0 && (
                    <AddDeviceModal onDeviceAdded={handleDeviceAdded}>
                      <Button>
                        <Plus className="w-4 h-4 mr-2" />
                        Add Your First Device
                      </Button>
                    </AddDeviceModal>
                  )}
                </div>
              </div>
            ) : (
              <div className="space-y-6">
                {/* Dashboard-style Stats Cards */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-6">
                  <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-muted-foreground">Total Devices</p>
                        <p className="text-2xl font-bold text-card-foreground">
                          {devicesLoading ? <span className="inline-block h-7 w-12 bg-muted rounded animate-pulse"></span> : totalDevices}
                        </p>
                        {filteredDevices.length !== devices.length && !devicesLoading && (
                          <p className="text-xs text-muted-foreground">{filteredDevices.length} shown</p>
                        )}
                      </div>
                      <div className="w-12 h-12 bg-blue-500/10 rounded-lg flex items-center justify-center">
                        <Cpu className="w-6 h-6 text-blue-500" />
                      </div>
                    </div>
                  </div>

                  <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-muted-foreground">Online</p>
                        <p className="text-2xl font-bold text-green-500">
                          {devicesLoading ? <span className="inline-block h-7 w-12 bg-muted rounded animate-pulse"></span> : onlineCount}
                        </p>
                        {!devicesLoading && (
                          <p className="text-xs text-muted-foreground">{uptimePercent}% uptime</p>
                        )}
                      </div>
                      <div className="w-12 h-12 bg-green-500/10 rounded-lg flex items-center justify-center">
                        <Wifi className="w-6 h-6 text-green-500" />
                      </div>
                    </div>
                  </div>

                  <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-muted-foreground">Alerts</p>
                        <p className="text-2xl font-bold text-orange-500">
                          {devicesLoading ? <span className="inline-block h-7 w-12 bg-muted rounded animate-pulse"></span> : alertsCount}
                        </p>
                      </div>
                      <div className="w-12 h-12 bg-orange-500/10 rounded-lg flex items-center justify-center">
                        <Bell className="w-6 h-6 text-orange-500" />
                      </div>
                    </div>
                  </div>

                  <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm font-medium text-muted-foreground">Security Score</p>
                        <p className="text-2xl font-bold text-primary">
                          {devicesLoading ? <span className="inline-block h-7 w-16 bg-muted rounded animate-pulse"></span> : `${securityScore}%`}
                        </p>
                      </div>
                      <div className="w-12 h-12 bg-primary/10 rounded-lg flex items-center justify-center">
                        <Shield className="w-6 h-6 text-primary" />
                      </div>
                    </div>
                  </div>
                </div>

                {/* Devices Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {devicesLoading && devices.length === 0 ? (
                    // Show skeleton cards when loading and no devices yet
                    [...Array(6)].map((_, i) => (
                      <Card key={i} className="animate-pulse">
                        <CardHeader className="pb-3">
                          <div className="flex items-start justify-between">
                            <div className="space-y-2 flex-1">
                              <div className="h-5 bg-muted rounded w-32"></div>
                              <div className="h-4 bg-muted rounded w-24"></div>
                            </div>
                            <div className="h-8 w-8 bg-muted rounded"></div>
                          </div>
                        </CardHeader>
                        <CardContent className="space-y-4">
                          <div className="space-y-2">
                            <div className="h-4 bg-muted rounded w-full"></div>
                            <div className="h-4 bg-muted rounded w-full"></div>
                            <div className="h-4 bg-muted rounded w-3/4"></div>
                          </div>
                          <div className="space-y-2">
                            <div className="h-3 bg-muted rounded w-20"></div>
                            <div className="h-4 bg-muted rounded w-full"></div>
                          </div>
                          <div className="flex items-center justify-between pt-2">
                            <div className="h-6 bg-muted rounded w-16"></div>
                            <div className="h-8 bg-muted rounded w-20"></div>
                          </div>
                        </CardContent>
                      </Card>
                    ))
                  ) : (
                    filteredDevices.map((device) => (
                    <Card key={device.id} className="hover:shadow-md transition-shadow">
                      <CardHeader className="pb-3">
                        <div className="flex items-start justify-between">
                          <div className="space-y-1">
                            <CardTitle className="text-lg">{device.device_name}</CardTitle>
                            <CardDescription className="flex items-center gap-1">
                              <Hash className="w-3 h-3" />
                              {device.device_id}
                            </CardDescription>
                          </div>
                          <DropdownMenu>
                            <DropdownMenuTrigger asChild>
                              <Button variant="ghost" size="sm">
                                <MoreHorizontal className="w-4 h-4" />
                              </Button>
                            </DropdownMenuTrigger>
                            <DropdownMenuContent align="end">
                              <EditDeviceModal
                                device={device}
                                onDeviceUpdated={handleDeviceUpdated}
                              >
                                <DropdownMenuItem onSelect={(e) => e.preventDefault()}>
                                  <Edit className="w-4 h-4 mr-2" />
                                  Edit
                                </DropdownMenuItem>
                              </EditDeviceModal>
                              <DeleteDeviceModal
                                device={device}
                                onDeviceDeleted={handleDeviceDeleted}
                              >
                                <DropdownMenuItem
                                  className="text-red-600"
                                  onSelect={(e) => e.preventDefault()}
                                >
                                  <Trash2 className="w-4 h-4 mr-2" />
                                  Delete
                                </DropdownMenuItem>
                              </DeleteDeviceModal>
                            </DropdownMenuContent>
                          </DropdownMenu>
                        </div>
                      </CardHeader>
                      <CardContent className="space-y-4">
                        <div className="space-y-2">
                          <div className="flex items-center gap-2 text-sm">
                            <MapPin className="w-4 h-4 text-muted-foreground" />
                            <span className="text-muted-foreground">Address:</span>
                            <span className="font-mono text-xs">{device.address}</span>
                          </div>
                          <div className="flex items-center gap-2 text-sm">
                            <Shield className="w-4 h-4 text-muted-foreground" />
                            <span className="text-muted-foreground">Identity:</span>
                            <span className="font-mono text-xs">{device.unique_identity}</span>
                          </div>
                          <div className="flex items-center gap-2 text-sm">
                            <Calendar className="w-4 h-4 text-muted-foreground" />
                            <span className="text-muted-foreground">Added:</span>
                            <span className="text-xs">{formatDate(device.created_at)}</span>
                          </div>
                        </div>

                        <div className="space-y-2">
                          <p className="text-sm text-muted-foreground">Description:</p>
                          <p className="text-sm">{device.description}</p>
                        </div>

                        <div className="flex items-center justify-between pt-2">
                          <Badge variant={Math.random() > 0.2 ? "default" : "secondary"}>
                            {Math.random() > 0.2 ? "Online" : "Offline"}
                          </Badge>
                          <Button variant="outline" size="sm">
                            View Details
                          </Button>
                        </div>
                      </CardContent>
                    </Card>
                    ))
                  )}
                </div>
              </div>
            )}
    </Layout>
  )
}

export default Devices
