import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/button'
import {
  Cpu,
  Wifi,
  Shield,
  Settings,
  BarChart3,
  Bell,
  LogOut,
  Search,
  Home,
  Users,
  Activity,
  Database,
  ChevronsUpDown,
  User,
  CreditCard,
  Sparkles,
  Plus,
  Edit,
  Trash2,
  MoreHorizontal,
  MapPin,
  Calendar,
  Hash
} from 'lucide-react'
import { Input } from '@/components/ui/input'
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarInset,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarProvider,
  SidebarTrigger,
} from '@/components/ui/sidebar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { Avatar, AvatarFallback, AvatarImage } from '@/components/ui/avatar'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Badge } from '@/components/ui/badge'
import AddDeviceModal from '@/components/AddDeviceModal'
import EditDeviceModal from '@/components/EditDeviceModal'
import DeleteDeviceModal from '@/components/DeleteDeviceModal'
import { getDevices, type Device } from '@/lib/deviceApi'

// Menu items for the sidebar
const menuItems = [
  {
    title: "Dashboard",
    icon: Home,
    url: "/dashboard",
  },
  {
    title: "Devices",
    icon: Cpu,
    url: "/devices",
    isActive: true,
  },
  {
    title: "Analytics",
    icon: BarChart3,
    url: "/analytics",
  },
  {
    title: "Users",
    icon: Users,
    url: "/users",
  },
  {
    title: "Activity",
    icon: Activity,
    url: "/activity",
  },
  {
    title: "Database",
    icon: Database,
    url: "/database",
  },
  {
    title: "Settings",
    icon: Settings,
    url: "/settings",
  },
]

interface UserInfo {
  id: number
  email: string
  created_at: string
}

const Devices = () => {
  const navigate = useNavigate()

  // Initialize user immediately - no loading state needed for this
  const initializeUser = () => {
    const token = localStorage.getItem('user_access_token')
    if (!token) {
      navigate('/login')
      return null
    }
    return {
      id: 1,
      email: "admin@iotdevices.com",
      created_at: new Date().toISOString()
    }
  }

  const [user] = useState<UserInfo | null>(initializeUser)
  const [devices, setDevices] = useState<Device[]>([])
  const [devicesLoading, setDevicesLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')

  // Helper functions for user display
  const getDisplayName = (email: string) => {
    return email.split('@')[0]
  }

  const getUserInitials = (email: string) => {
    const name = getDisplayName(email)
    return name.slice(0, 2).toUpperCase()
  }

  const handleLogout = () => {
    localStorage.removeItem('user_access_token')
    localStorage.removeItem('user_refresh_token')
    navigate('/login')
  }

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

    // Fetch devices immediately if we have a user (which we should)
    if (user) {
      fetchDevices()
    }
  }, [navigate, user])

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

  // If no user, navigation to login already happened in initializeUser
  if (!user) {
    return null // This should rarely happen since we redirect immediately
  }

  return (
    <SidebarProvider>
      <div className="min-h-screen flex w-full bg-background">
        <Sidebar collapsible="icon">
          <SidebarHeader>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton size="lg" asChild>
                  <a href="/dashboard">
                    <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-gradient-to-br from-primary to-primary/80">
                      <Cpu className="size-4 text-primary-foreground" />
                    </div>
                    <div className="grid flex-1 text-left text-sm leading-tight">
                      <span className="truncate font-semibold">Catiline</span>
                      <span className="truncate text-xs">IoT Platform</span>
                    </div>
                  </a>
                </SidebarMenuButton>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarHeader>
          <SidebarContent>
            <SidebarGroup>
              <SidebarGroupLabel>Navigation</SidebarGroupLabel>
              <SidebarGroupContent>
                <SidebarMenu>
                  {menuItems.map((item) => (
                    <SidebarMenuItem key={item.title}>
                      <SidebarMenuButton asChild isActive={item.isActive} tooltip={item.title}>
                        <a href={item.url}>
                          <item.icon className="w-4 h-4" />
                          <span>{item.title}</span>
                        </a>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  ))}
                </SidebarMenu>
              </SidebarGroupContent>
            </SidebarGroup>
          </SidebarContent>
          <SidebarFooter>
            <SidebarMenu>
              <SidebarMenuItem>
                <DropdownMenu>
                  <DropdownMenuTrigger asChild>
                    <SidebarMenuButton
                      size="lg"
                      className="data-[state=open]:bg-sidebar-accent data-[state=open]:text-sidebar-accent-foreground"
                    >
                      <Avatar className="h-8 w-8 rounded-lg">
                        <AvatarImage src="/avatars/user.jpg" alt={getDisplayName(user.email)} />
                        <AvatarFallback className="rounded-lg">{getUserInitials(user.email)}</AvatarFallback>
                      </Avatar>
                      <div className="grid flex-1 text-left text-sm leading-tight">
                        <span className="truncate font-semibold">{getDisplayName(user.email)}</span>
                        <span className="truncate text-xs">{user.email}</span>
                      </div>
                      <ChevronsUpDown className="ml-auto size-4" />
                    </SidebarMenuButton>
                  </DropdownMenuTrigger>
                  <DropdownMenuContent
                    className="w-[--radix-dropdown-menu-trigger-width] min-w-56 rounded-lg"
                    side="bottom"
                    align="end"
                    sideOffset={4}
                  >
                    <DropdownMenuLabel className="p-0 font-normal">
                      <div className="flex items-center gap-2 px-1 py-1.5 text-left text-sm">
                        <Avatar className="h-8 w-8 rounded-lg">
                          <AvatarImage src="/avatars/user.jpg" alt={getDisplayName(user.email)} />
                          <AvatarFallback className="rounded-lg">{getUserInitials(user.email)}</AvatarFallback>
                        </Avatar>
                        <div className="grid flex-1 text-left text-sm leading-tight">
                          <span className="truncate font-semibold">{getDisplayName(user.email)}</span>
                          <span className="truncate text-xs">{user.email}</span>
                        </div>
                      </div>
                    </DropdownMenuLabel>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem>
                      <Sparkles className="mr-2 h-4 w-4" />
                      Upgrade to Pro
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem>
                      <User className="mr-2 h-4 w-4" />
                      Account
                    </DropdownMenuItem>
                    <DropdownMenuItem>
                      <CreditCard className="mr-2 h-4 w-4" />
                      Billing
                    </DropdownMenuItem>
                    <DropdownMenuItem>
                      <Bell className="mr-2 h-4 w-4" />
                      Notifications
                    </DropdownMenuItem>
                    <DropdownMenuSeparator />
                    <DropdownMenuItem onClick={handleLogout}>
                      <LogOut className="mr-2 h-4 w-4" />
                      Log out
                    </DropdownMenuItem>
                  </DropdownMenuContent>
                </DropdownMenu>
              </SidebarMenuItem>
            </SidebarMenu>
          </SidebarFooter>
        </Sidebar>
        <SidebarInset>
          {/* Header */}
          <header className="bg-card shadow-sm border-b border-border">
            <div className="flex justify-between items-center h-16 px-4">
              <div className="flex items-center gap-4">
                <SidebarTrigger />
                <div>
                  <p className="text-xl font-semibold text-card-foreground">Devices</p>
                  <p className="text-sm text-muted-foreground">Manage your IoT devices</p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-4 h-4" />
                  <Input
                    placeholder="Search devices..."
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                    className="pl-10 w-64"
                  />
                </div>
                {devicesLoading && (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <div className="w-4 h-4 border-2 border-muted border-t-primary rounded-full animate-spin"></div>
                    <span>Loading devices...</span>
                  </div>
                )}
                <AddDeviceModal onDeviceAdded={handleDeviceAdded}>
                  <Button className="text-white">
                    <Plus className="w-4 h-4 mr-2" />
                    Add Device
                  </Button>
                </AddDeviceModal>
              </div>
            </div>
          </header>

          {/* Main Content */}
          <main className="flex-1 p-6">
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
                {/* Stats Summary */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Total Devices</CardTitle>
                      <Cpu className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      {devicesLoading ? (
                        <div className="space-y-2">
                          <div className="h-8 bg-muted rounded w-16 animate-pulse"></div>
                          <div className="h-3 bg-muted rounded w-20 animate-pulse"></div>
                        </div>
                      ) : (
                        <>
                          <div className="text-2xl font-bold">{devices.length}</div>
                          <p className="text-xs text-muted-foreground">
                            {filteredDevices.length !== devices.length && `${filteredDevices.length} shown`}
                          </p>
                        </>
                      )}
                    </CardContent>
                  </Card>
                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Online Devices</CardTitle>
                      <Wifi className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      {devicesLoading ? (
                        <div className="space-y-2">
                          <div className="h-8 bg-muted rounded w-16 animate-pulse"></div>
                          <div className="h-3 bg-muted rounded w-20 animate-pulse"></div>
                        </div>
                      ) : (
                        <>
                          <div className="text-2xl font-bold">{Math.floor(devices.length * 0.8)}</div>
                          <p className="text-xs text-muted-foreground">
                            {Math.round((Math.floor(devices.length * 0.8) / devices.length) * 100) || 0}% uptime
                          </p>
                        </>
                      )}
                    </CardContent>
                  </Card>
                  <Card>
                    <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
                      <CardTitle className="text-sm font-medium">Recent Activity</CardTitle>
                      <Activity className="h-4 w-4 text-muted-foreground" />
                    </CardHeader>
                    <CardContent>
                      {devicesLoading ? (
                        <div className="space-y-2">
                          <div className="h-8 bg-muted rounded w-16 animate-pulse"></div>
                          <div className="h-3 bg-muted rounded w-20 animate-pulse"></div>
                        </div>
                      ) : (
                        <>
                          <div className="text-2xl font-bold">{devices.length > 0 ? Math.floor(Math.random() * 50) + 10 : 0}</div>
                          <p className="text-xs text-muted-foreground">
                            Events in last 24h
                          </p>
                        </>
                      )}
                    </CardContent>
                  </Card>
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
          </main>
        </SidebarInset>
      </div>
    </SidebarProvider>
  )
}

export default Devices
