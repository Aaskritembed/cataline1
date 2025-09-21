import { useState } from 'react'
import { useNavigate } from 'react-router'
import { Button } from '@/components/ui/button'
import {
  Cpu,
  // Settings,
  // BarChart3,
  Bell,
  LogOut,
  Search,
  // Home,
  // Users,
  // Activity,
  // Database,
  ChevronsUpDown,
  User,
  CreditCard,
  Sparkles,
  Monitor,
  Target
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

interface LayoutProps {
  children: React.ReactNode
  title: string
  searchPlaceholder?: string
  onSearch?: (value: string) => void
  searchValue?: string
  headerActions?: React.ReactNode
}

// Menu items for the sidebar
const menuItems = [
  // {
  //   title: "Dashboard",
  //   icon: Home,
  //   url: "/dashboard",
  // },
  {
    title: "Devices",
    icon: Cpu,
    url: "/devices",
  },
  {
    title: "Advertisements",
    icon: Monitor,
    url: "/advertisements",
  },
  {
    title: "Campaigns",
    icon: Target,
    url: "/campaigns",
  },
  // {
  //   title: "Analytics",
  //   icon: BarChart3,
  //   url: "/analytics",
  // },
  // {
  //   title: "Users",
  //   icon: Users,
  //   url: "/users",
  // },
  // {
  //   title: "Activity",
  //   icon: Activity,
  //   url: "/activity",
  // },
  // {
  //   title: "Database",
  //   icon: Database,
  //   url: "/database",
  // },
  // {
  //   title: "Settings",
  //   icon: Settings,
  //   url: "/settings",
  // },
]

const Layout = ({ children, title, searchPlaceholder = "Search...", onSearch, searchValue, headerActions }: LayoutProps) => {
  const navigate = useNavigate()

  // Initialize user immediately - no loading state needed for this
  const initializeUser = () => {
    const token = localStorage.getItem('user_access_token')
    if (!token) {
      navigate('/login')
      return null
    }
    return { email: 'admin@iotdevices.com' }
  }

  const [user] = useState<{ email: string } | null>(initializeUser)

  // Helper function to get user initials
  const getUserInitials = (email: string) => {
    const name = email.split('@')[0]
    return name.slice(0, 2).toUpperCase()
  }

  // Helper function to get display name from email
  const getDisplayName = (email: string) => {
    const name = email.split('@')[0]
    return name.charAt(0).toUpperCase() + name.slice(1)
  }

  const handleLogout = () => {
    localStorage.removeItem('user_access_token')
    localStorage.removeItem('user_refresh_token')
    navigate('/login')
  }

  // Get current path to determine active menu item
  const currentPath = window.location.pathname

  // If no user, navigation to login already happened in initializeUser
  if (!user) {
    return null
  }

  return (
    <SidebarProvider>
      <div className="min-h-screen flex w-full bg-background">
        <Sidebar collapsible="icon">
          <SidebarHeader>
            <SidebarMenu>
              <SidebarMenuItem>
                <SidebarMenuButton size="lg" asChild>
                  <a href="/devices">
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
                      <SidebarMenuButton 
                        asChild 
                        isActive={currentPath === item.url} 
                        tooltip={item.title}
                      >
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
              <div className="flex items-center space-x-4">
                <SidebarTrigger />
                <p className="text-xl font-semibold text-card-foreground">{title}</p>
              </div>

              {/* Search Bar */}
              <div className="flex-1 max-w-lg mx-8">
                <div className="relative">
                  <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 text-muted-foreground w-4 h-4" />
                  <Input
                    placeholder={searchPlaceholder}
                    value={searchValue || ''}
                    onChange={(e) => onSearch?.(e.target.value)}
                    className="pl-10 bg-background border-border focus:bg-card"
                  />
                </div>
              </div>

              {/* Header Actions and User Menu */}
              <div className="flex items-center space-x-4">
                {headerActions}
                <Button variant="ghost" size="sm">
                  <Bell className="w-4 h-4" />
                </Button>
                <span className="text-sm text-card-foreground">Welcome, {user.email}</span>
              </div>
            </div>
          </header>

          {/* Main Content */}
          <main className="flex-1 p-6">
            {children}
          </main>
        </SidebarInset>
      </div>
    </SidebarProvider>
  )
}

export default Layout
