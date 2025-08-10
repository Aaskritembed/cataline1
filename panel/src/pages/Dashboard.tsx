import { Button } from '@/components/ui/button'
import {
  Cpu,
  Wifi,
  Shield,
  Settings,
  BarChart3,
  Bell
} from 'lucide-react'
import Layout from '@/components/Layout'
import AddDeviceModal from '@/components/AddDeviceModal'

const Dashboard = () => {
  return (
    <Layout title="Dashboard" searchPlaceholder="Search devices...">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm font-medium text-muted-foreground">Total Devices</p>
                <p className="text-2xl font-bold text-card-foreground">24</p>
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
                <p className="text-2xl font-bold text-green-500">18</p>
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
                <p className="text-2xl font-bold text-orange-500">3</p>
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
                <p className="text-2xl font-bold text-primary">94%</p>
              </div>
              <div className="w-12 h-12 bg-primary/10 rounded-lg flex items-center justify-center">
                <Shield className="w-6 h-6 text-primary" />
              </div>
            </div>
          </div>
        </div>

        {/* Quick Actions */}
        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6 mb-8">
          <div className="lg:col-span-3">
            <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
              <h3 className="text-lg font-semibold text-card-foreground mb-4">Recent Activity</h3>
              <div className="space-y-4">
                <div className="flex items-center space-x-3 p-3 bg-muted rounded-lg">
                  <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-card-foreground">Device "Sensor-001" came online</p>
                    <p className="text-xs text-muted-foreground">2 minutes ago</p>
                  </div>
                </div>
                <div className="flex items-center space-x-3 p-3 bg-muted rounded-lg">
                  <div className="w-2 h-2 bg-orange-500 rounded-full"></div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-card-foreground">Temperature alert from "Sensor-003"</p>
                    <p className="text-xs text-muted-foreground">15 minutes ago</p>
                  </div>
                </div>
                <div className="flex items-center space-x-3 p-3 bg-muted rounded-lg">
                  <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                  <div className="flex-1">
                    <p className="text-sm font-medium text-card-foreground">Firmware update completed for 5 devices</p>
                    <p className="text-xs text-muted-foreground">1 hour ago</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="lg:col-span-1">
            <div className="bg-card rounded-xl shadow-sm p-4 border border-border">
              <h3 className="text-lg font-semibold text-card-foreground mb-4">Quick Actions</h3>
              <div className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-1 gap-3">
                <AddDeviceModal>
                  <Button className="w-full justify-start h-auto py-3 px-4" variant="outline">
                    <Cpu className="w-4 h-4 mr-2 flex-shrink-0" />
                    <span className="text-sm truncate">Add New Device</span>
                  </Button>
                </AddDeviceModal>
                <Button className="w-full justify-start h-auto py-3 px-4" variant="outline">
                  <BarChart3 className="w-4 h-4 mr-2 flex-shrink-0" />
                  <span className="text-sm truncate">View Analytics</span>
                </Button>
                <Button className="w-full justify-start h-auto py-3 px-4" variant="outline">
                  <Settings className="w-4 h-4 mr-2 flex-shrink-0" />
                  <span className="text-sm truncate">System Settings</span>
                </Button>
              </div>
            </div>
          </div>
        </div>

        {/* System Status */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 mb-8">
          <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
            <h3 className="text-lg font-semibold text-card-foreground mb-4">System Status</h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">CPU Usage</span>
                <span className="text-sm font-medium text-card-foreground">45%</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Memory</span>
                <span className="text-sm font-medium text-card-foreground">2.1GB</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Storage</span>
                <span className="text-sm font-medium text-card-foreground">78%</span>
              </div>
            </div>
          </div>

          <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
            <h3 className="text-lg font-semibold text-card-foreground mb-4">Network Status</h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Connected Devices</span>
                <span className="text-sm font-medium text-card-foreground">24</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Data Transfer</span>
                <span className="text-sm font-medium text-card-foreground">1.2MB/s</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Uptime</span>
                <span className="text-sm font-medium text-card-foreground">99.9%</span>
              </div>
            </div>
          </div>

          <div className="bg-card rounded-xl shadow-sm p-6 border border-border">
            <h3 className="text-lg font-semibold text-card-foreground mb-4">Security</h3>
            <div className="space-y-3">
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Threats Blocked</span>
                <span className="text-sm font-medium text-card-foreground">0</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Last Scan</span>
                <span className="text-sm font-medium text-card-foreground">2h ago</span>
              </div>
              <div className="flex justify-between items-center">
                <span className="text-sm text-muted-foreground">Status</span>
                <span className="text-sm font-medium text-green-500">Secure</span>
              </div>
            </div>
          </div>
        </div>
    </Layout>
  )
}

export default Dashboard