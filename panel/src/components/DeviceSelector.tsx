import { useState, useEffect } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Checkbox } from '@/components/ui/checkbox'
import { Badge } from '@/components/ui/badge'
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select'
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from '@/components/ui/tabs'
import {
  Users,
  Tag,
  Plus,
  X,
  Cpu,
  MapPin,
  Hash,
  AlertCircle
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { getDevices, type Device } from '@/lib/deviceApi'
import axios from 'axios'

interface DeviceSelection {
  device_ids: number[]
  tag_filters: Record<string, string>
  include_all: boolean
}

interface DeviceSelectorProps {
  selection: DeviceSelection
  onSelectionChange: (selection: DeviceSelection) => void
}

interface DeviceTag {
  id: number
  device_id: number
  tag_name: string
  tag_value: string
  created_at: string
}

const DeviceSelector = ({ selection, onSelectionChange }: DeviceSelectorProps) => {
  const [devices, setDevices] = useState<Device[]>([])
  const [deviceTags, setDeviceTags] = useState<Record<number, DeviceTag[]>>({})
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [searchTerm, setSearchTerm] = useState('')
  
  // Tag filter form
  const [newTagName, setNewTagName] = useState('')
  const [newTagValue, setNewTagValue] = useState('')
  const [availableTagNames, setAvailableTagNames] = useState<string[]>([])

  useEffect(() => {
    fetchDevicesAndTags()
  }, [])

  const fetchDevicesAndTags = async () => {
    try {
      setLoading(true)
      const token = localStorage.getItem('user_access_token')
      if (!token) return

      // Fetch devices
      const devicesData = await getDevices(token)
      setDevices(devicesData)

      // Fetch tags for each device
      const tagsData: Record<number, DeviceTag[]> = {}
      const allTagNames = new Set<string>()

      for (const device of devicesData) {
        try {
          const response = await axios.get(
            `${import.meta.env.VITE_API_BASE_URL}/devices/${device.id}/tags`,
            { headers: { Authorization: `Bearer ${token}` } }
          )
          tagsData[device.id] = response.data
          response.data.forEach((tag: DeviceTag) => allTagNames.add(tag.tag_name))
        } catch (err) {
          tagsData[device.id] = []
        }
      }

      setDeviceTags(tagsData)
      setAvailableTagNames(Array.from(allTagNames))
    } catch (err) {
      setError('Failed to load devices and tags')
    } finally {
      setLoading(false)
    }
  }

  const handleDeviceToggle = (deviceId: number) => {
    const newDeviceIds = selection.device_ids.includes(deviceId)
      ? selection.device_ids.filter(id => id !== deviceId)
      : [...selection.device_ids, deviceId]

    onSelectionChange({
      ...selection,
      device_ids: newDeviceIds,
      include_all: false
    })
  }

  const handleIncludeAllToggle = () => {
    onSelectionChange({
      ...selection,
      include_all: !selection.include_all,
      device_ids: selection.include_all ? [] : selection.device_ids
    })
  }

  const handleAddTagFilter = () => {
    if (newTagName && newTagValue) {
      onSelectionChange({
        ...selection,
        tag_filters: {
          ...selection.tag_filters,
          [newTagName]: newTagValue
        },
        include_all: false
      })
      setNewTagName('')
      setNewTagValue('')
    }
  }

  const handleRemoveTagFilter = (tagName: string) => {
    const newTagFilters = { ...selection.tag_filters }
    delete newTagFilters[tagName]
    onSelectionChange({
      ...selection,
      tag_filters: newTagFilters
    })
  }

  const getDevicesByTagFilters = () => {
    if (Object.keys(selection.tag_filters).length === 0) return []
    
    return devices.filter(device => {
      const tags = deviceTags[device.id] || []
      return Object.entries(selection.tag_filters).every(([tagName, tagValue]) =>
        tags.some(tag => tag.tag_name === tagName && tag.tag_value === tagValue)
      )
    })
  }

  const filteredDevices = devices.filter(device =>
    device.device_name.toLowerCase().includes(searchTerm.toLowerCase()) ||
    device.device_id.toLowerCase().includes(searchTerm.toLowerCase())
  )

  const selectedDevicesCount = selection.include_all
    ? devices.length
    : new Set([...selection.device_ids, ...getDevicesByTagFilters().map(d => d.id)]).size

  if (loading) {
    return (
      <div className="text-center py-8">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500 mx-auto mb-4"></div>
        <p className="text-muted-foreground">Loading devices...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="text-center py-8">
        <p className="text-red-500 mb-4">{error}</p>
        <Button onClick={fetchDevicesAndTags} variant="outline">
          Try Again
        </Button>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      {/* Selection Summary */}
      <Card className={selectedDevicesCount > 0 ? 'border-primary/20 bg-primary/5' : ''}>
        <CardHeader>
          <CardTitle className="text-base flex items-center gap-2">
            <Users className="w-4 h-4" />
            Device Selection Summary
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div className="flex items-center justify-between">
            <span className="text-muted-foreground">Selected devices:</span>
            <div className="flex items-center gap-2">
              <Badge
                variant={selectedDevicesCount > 0 ? "default" : "secondary"}
                className="text-lg px-3 py-1"
              >
                {selectedDevicesCount} / {devices.length}
              </Badge>
              {selectedDevicesCount > 0 && (
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
              )}
            </div>
          </div>
          {selectedDevicesCount > 0 && (
            <div className="mt-3 text-sm text-muted-foreground">
              {selection.include_all
                ? "All devices selected"
                : selection.device_ids.length > 0 && Object.keys(selection.tag_filters).length > 0
                  ? "Manual selection + tag filters active"
                  : selection.device_ids.length > 0
                    ? "Manual selection active"
                    : "Tag filters active"
              }
            </div>
          )}
        </CardContent>
      </Card>

      <Tabs defaultValue="manual" className="w-full">
        <TabsList className="grid w-full grid-cols-3 gap-2 bg-transparent border-0 mb-6">
          <TabsTrigger value="manual">Manual Selection</TabsTrigger>
          <TabsTrigger value="tags">Tag Filters</TabsTrigger>
          <TabsTrigger value="all">All Devices</TabsTrigger>
        </TabsList>

        <TabsContent value="manual" className="space-y-4 mt-0">
          <div className="space-y-2">
            <Label>Search Devices</Label>
            <Input
              placeholder="Search by name or ID..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-h-96 overflow-y-auto scrollbar-hide">
            {filteredDevices.map((device) => {
              const isSelected = selection.device_ids.includes(device.id)
              return (
                <Card
                  key={device.id}
                  className={`cursor-pointer transition-all duration-200 hover:shadow-md ${
                    isSelected
                      ? 'border-green-500/50 bg-green-500/5'
                      : 'hover:border-muted-foreground/20'
                  }`}
                  onClick={() => handleDeviceToggle(device.id)}
                >
                  <CardContent className="p-4">
                    {/* Header Row */}
                    <div className="flex items-center justify-between mb-3">
                      <div className="flex items-center gap-3">
                        <div className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors ${
                          isSelected
                            ? 'bg-muted text-muted-foreground'
                            : 'bg-muted text-muted-foreground'
                        }`}>
                          <Cpu className="w-4 h-4" />
                        </div>
                      </div>
                      {isSelected && (
                        <div className="w-6 h-6 bg-green-500 rounded-full flex items-center justify-center">
                          <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                          </svg>
                        </div>
                      )}
                    </div>

                    {/* Device Name */}
                    <h4 className="font-medium mb-2 text-foreground">
                      {device.device_name}
                    </h4>

                    {/* Device Details */}
                    <div className="space-y-1">
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <Hash className="w-3 h-3" />
                        <span className="font-mono">{device.device_id}</span>
                      </div>
                      <div className="flex items-center gap-2 text-sm text-muted-foreground">
                        <MapPin className="w-3 h-3" />
                        <span>{device.address}</span>
                      </div>
                    </div>

                    {/* Device Tags */}
                    {deviceTags[device.id] && deviceTags[device.id].length > 0 && (
                      <div className="flex flex-wrap gap-1 mt-3">
                        {deviceTags[device.id].map((tag) => (
                          <Badge
                            key={tag.id}
                            variant="outline"
                            className="text-xs"
                          >
                            {tag.tag_name}: {tag.tag_value}
                          </Badge>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              )
            })}
          </div>
        </TabsContent>

        <TabsContent value="tags" className="space-y-4 mt-0">
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Add Tag Filter</CardTitle>
              <CardDescription>
                Select devices based on their tags. Devices matching ALL filters will be selected.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label>Tag Name</Label>
                  <Select value={newTagName} onValueChange={setNewTagName}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select tag name" />
                    </SelectTrigger>
                    <SelectContent>
                      {availableTagNames.map((tagName) => (
                        <SelectItem key={tagName} value={tagName}>
                          {tagName}
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
                <div className="space-y-2">
                  <Label>Tag Value</Label>
                  <Input
                    placeholder="Enter tag value"
                    value={newTagValue}
                    onChange={(e) => setNewTagValue(e.target.value)}
                  />
                </div>
              </div>
              <Button
                onClick={handleAddTagFilter}
                disabled={!newTagName || !newTagValue}
                className="w-full bg-blue-500 hover:bg-blue-600 text-white"
              >
                <Plus className="w-4 h-4 mr-2" />
                Add Filter
              </Button>
            </CardContent>
          </Card>

          {/* Active Filters */}
          {Object.keys(selection.tag_filters).length > 0 && (
            <Card className="border-blue-200 bg-blue-50/30">
              <CardHeader>
                <CardTitle className="text-base flex items-center gap-2">
                  <Tag className="w-4 h-4 text-blue-500" />
                  Active Filters
                  <Badge variant="secondary" className="bg-blue-100 text-blue-700">
                    {Object.keys(selection.tag_filters).length}
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap gap-2">
                  {Object.entries(selection.tag_filters).map(([tagName, tagValue]) => (
                    <Badge
                      key={tagName}
                      className="bg-blue-500 text-white flex items-center gap-2 px-3 py-1"
                    >
                      <Tag className="w-3 h-3" />
                      <span>{tagName}: {tagValue}</span>
                      <Button
                        variant="ghost"
                        size="sm"
                        className="h-auto p-0 ml-1 hover:bg-blue-600 text-white"
                        onClick={() => handleRemoveTagFilter(tagName)}
                      >
                        <X className="w-3 h-3" />
                      </Button>
                    </Badge>
                  ))}
                </div>

                {getDevicesByTagFilters().length > 0 ? (
                  <div className="p-3 bg-green-50 border border-green-200 rounded-lg">
                    <div className="flex items-center gap-2 mb-2">
                      <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                      <p className="text-sm font-medium text-green-700">
                        {getDevicesByTagFilters().length} devices match your filters
                      </p>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      {getDevicesByTagFilters().map((device) => (
                        <Badge key={device.id} variant="outline" className="border-green-300 text-green-700">
                          {device.device_name}
                        </Badge>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="p-3 bg-orange-50 border border-orange-200 rounded-lg">
                    <div className="flex items-center gap-2">
                      <AlertCircle className="w-4 h-4 text-orange-500" />
                      <p className="text-sm text-orange-700">
                        No devices match the current filters
                      </p>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          )}
        </TabsContent>

        <TabsContent value="all" className="space-y-4 mt-0">
          <Card className={`transition-all duration-200 ${
            selection.include_all ? 'ring-2 ring-blue-500 bg-blue-50/50 border-blue-200' : ''
          }`}>
            <CardHeader>
              <CardTitle className="text-base flex items-center gap-2">
                <Users className="w-4 h-4" />
                Select All Devices
              </CardTitle>
              <CardDescription>
                Deploy the campaign to all your registered devices.
              </CardDescription>
            </CardHeader>
            <CardContent className="space-y-4">
              <div className="flex items-center space-x-3">
                <Checkbox
                  id="include-all"
                  checked={selection.include_all}
                  onCheckedChange={handleIncludeAllToggle}
                  className={selection.include_all ? 'border-blue-500 bg-blue-500' : ''}
                />
                <Label
                  htmlFor="include-all"
                  className={`text-sm font-medium cursor-pointer transition-colors ${
                    selection.include_all ? 'text-blue-700' : 'text-foreground'
                  }`}
                >
                  Include all devices ({devices.length} total)
                </Label>
                {selection.include_all && (
                  <Badge className="bg-blue-500 text-white">
                    All Selected
                  </Badge>
                )}
              </div>

              {selection.include_all && (
                <div className="p-4 bg-blue-50 border border-blue-200 rounded-lg">
                  <div className="flex items-center gap-2 text-blue-700">
                    <div className="w-2 h-2 bg-blue-500 rounded-full"></div>
                    <p className="text-sm font-medium">
                      All {devices.length} devices will be included in this campaign
                    </p>
                  </div>
                  <div className="mt-2 text-xs text-blue-600">
                    This includes any new devices added to your account
                  </div>
                </div>
              )}

              {/* Show device preview when all selected */}
              {selection.include_all && devices.length > 0 && (
                <div className="mt-4">
                  <h4 className="text-sm font-medium text-muted-foreground mb-2">Device Preview:</h4>
                  <div className="grid grid-cols-2 gap-2 max-h-32 overflow-y-auto">
                    {devices.slice(0, 6).map((device) => (
                      <div key={device.id} className="flex items-center gap-2 p-2 bg-background rounded border text-xs">
                        <div className="w-2 h-2 bg-green-500 rounded-full"></div>
                        <span className="truncate">{device.device_name}</span>
                      </div>
                    ))}
                    {devices.length > 6 && (
                      <div className="flex items-center justify-center p-2 bg-muted rounded border text-xs text-muted-foreground">
                        +{devices.length - 6} more
                      </div>
                    )}
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}

export default DeviceSelector
