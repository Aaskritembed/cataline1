import { useState, type ReactNode } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import { Textarea } from '@/components/ui/textarea'
import {
  ArrowLeft,
  ArrowRight,
  Target,
  Calendar,
  Users,
  Play,
  CheckCircle
} from 'lucide-react'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import DeviceSelector from './DeviceSelector'
import AdvertisementScheduler from './AdvertisementScheduler'
import axios from 'axios'

interface CampaignWizardProps {
  children: ReactNode
  onCampaignCreated?: (campaign: any) => void
}

interface CampaignData {
  name: string
  description: string
  start_date: string
  end_date: string
}

interface DeviceSelection {
  device_ids: number[]
  tag_filters: Record<string, string>
  include_all: boolean
}

interface AdvertisementLink {
  advertisement_id: number
  play_type: string
  scheduled_start?: string
  scheduled_end?: string
  priority: number
}

const CampaignWizard = ({ children, onCampaignCreated }: CampaignWizardProps) => {
  const [open, setOpen] = useState(false)
  const [currentStep, setCurrentStep] = useState(0)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  // Form data
  const [campaignData, setCampaignData] = useState<CampaignData>({
    name: '',
    description: '',
    start_date: '',
    end_date: ''
  })
  const [deviceSelection, setDeviceSelection] = useState<DeviceSelection>({
    device_ids: [],
    tag_filters: {},
    include_all: false
  })
  const [advertisements, setAdvertisements] = useState<AdvertisementLink[]>([])

  const steps = [
    {
      title: 'Campaign Details',
      description: 'Basic information about your campaign',
      icon: Target
    },
    {
      title: 'Select Devices',
      description: 'Choose which devices will display your content',
      icon: Users
    },
    {
      title: 'Schedule Content',
      description: 'Link advertisements and set schedules',
      icon: Calendar
    },
    {
      title: 'Review & Deploy',
      description: 'Review your campaign and deploy to devices',
      icon: Play
    }
  ]

  const resetForm = () => {
    setCurrentStep(0)
    setCampaignData({
      name: '',
      description: '',
      start_date: '',
      end_date: ''
    })
    setDeviceSelection({
      device_ids: [],
      tag_filters: {},
      include_all: false
    })
    setAdvertisements([])
    setError(null)
  }

  const handleClose = () => {
    setOpen(false)
    resetForm()
  }

  const handleNext = () => {
    if (currentStep < steps.length - 1) {
      setCurrentStep(currentStep + 1)
    }
  }

  const handlePrevious = () => {
    if (currentStep > 0) {
      setCurrentStep(currentStep - 1)
    }
  }

  const validateCurrentStep = () => {
    switch (currentStep) {
      case 0:
        // Validate campaign name and dates
        if (campaignData.name.trim() === '') return false
        
        // If both dates are provided, end date must be after start date
        if (campaignData.start_date && campaignData.end_date) {
          const startDate = new Date(campaignData.start_date)
          const endDate = new Date(campaignData.end_date)
          if (endDate <= startDate) {
            setError('End date must be after start date')
            return false
          }
        }
        setError(null) // Clear error if validation passes
        return true
      case 1:
        return deviceSelection.device_ids.length > 0 || 
               Object.keys(deviceSelection.tag_filters).length > 0 || 
               deviceSelection.include_all
      case 2:
        return advertisements.length > 0
      default:
        return true
    }
  }

  const handleCreateAndDeploy = async () => {
    try {
      setLoading(true)
      setError(null)
      
      const token = localStorage.getItem('user_access_token')
      if (!token) {
        throw new Error('Authentication required')
      }

      // Step 1: Create campaign
      const campaignResponse = await axios.post(
        `${import.meta.env.VITE_API_BASE_URL}/campaigns`,
        {
          name: campaignData.name,
          description: campaignData.description,
          start_date: campaignData.start_date || null,
          end_date: campaignData.end_date || null
        },
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      )

      const campaign = campaignResponse.data

      // Step 2: Deploy campaign
      await axios.post(
        `${import.meta.env.VITE_API_BASE_URL}/campaigns/${campaign.id}/deploy`,
        {
          campaign_id: campaign.id,
          device_selection: deviceSelection,
          advertisements: advertisements,
          force_redeploy: false
        },
        {
          headers: { Authorization: `Bearer ${token}` }
        }
      )

      // Success
      onCampaignCreated?.(campaign)
      handleClose()
      
    } catch (error: any) {
      console.error('Failed to create campaign:', error)
      setError(error.response?.data?.detail || 'Failed to create campaign')
    } finally {
      setLoading(false)
    }
  }

  const renderStepContent = () => {
    switch (currentStep) {
      case 0:
        return (
          <div className="space-y-4">
            <div className="space-y-2">
              <Label htmlFor="name">Campaign Name *</Label>
              <Input
                id="name"
                placeholder="e.g., Summer Sale 2025"
                value={campaignData.name}
                onChange={(e) => setCampaignData(prev => ({ ...prev, name: e.target.value }))}
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="Describe your marketing campaign..."
                value={campaignData.description}
                onChange={(e) => setCampaignData(prev => ({ ...prev, description: e.target.value }))}
                rows={3}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div className="space-y-2">
                <Label htmlFor="start_date">Start Date</Label>
                <Input
                  id="start_date"
                  type="datetime-local"
                  value={campaignData.start_date}
                  onChange={(e) => {
                    setCampaignData(prev => ({ ...prev, start_date: e.target.value }))
                    // Clear error when user changes date
                    if (error?.includes('date')) setError(null)
                  }}
                />
              </div>
              <div className="space-y-2">
                <Label htmlFor="end_date">End Date</Label>
                <Input
                  id="end_date"
                  type="datetime-local"
                  value={campaignData.end_date}
                  min={campaignData.start_date || undefined} // Prevent selecting before start date
                  onChange={(e) => {
                    const newEndDate = e.target.value
                    
                    // Validate end date is after start date
                    if (campaignData.start_date && newEndDate) {
                      const startDate = new Date(campaignData.start_date)
                      const endDate = new Date(newEndDate)
                      
                      if (endDate <= startDate) {
                        setError('End date must be after start date')
                        return // Don't update if invalid
                      }
                    }
                    
                    setError(null) // Clear error if valid
                    setCampaignData(prev => ({ ...prev, end_date: newEndDate }))
                  }}
                />
              </div>
            </div>
            
            {/* Show validation error */}
            {error && currentStep === 0 && (
              <div className="p-3 bg-red-50 dark:bg-red-950/20 border border-red-200 dark:border-red-800 rounded-md">
                <p className="text-red-600 dark:text-red-400 text-sm">{error}</p>
              </div>
            )}
          </div>
        )

      case 1:
        return (
          <DeviceSelector
            selection={deviceSelection}
            onSelectionChange={setDeviceSelection}
          />
        )

      case 2:
        return (
          <AdvertisementScheduler
            advertisements={advertisements}
            onAdvertisementsChange={setAdvertisements}
          />
        )

      case 3:
        return (
          <div className="space-y-6">
            <div className="text-center">
              <CheckCircle className="w-16 h-16 text-green-500 mx-auto mb-4" />
              <h3 className="text-lg font-semibold mb-2">Ready to Deploy!</h3>
              <p className="text-muted-foreground">
                Review your campaign settings and deploy to selected devices.
              </p>
            </div>

            {/* Campaign Summary */}
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Campaign Summary</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Name:</span>
                  <span className="font-medium">{campaignData.name}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Devices:</span>
                  <span className="font-medium">
                    {deviceSelection.include_all ? 'All devices' : 
                     `${deviceSelection.device_ids.length} selected`}
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Advertisements:</span>
                  <span className="font-medium">{advertisements.length} linked</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-muted-foreground">Duration:</span>
                  <span className="font-medium">
                    {campaignData.start_date && campaignData.end_date ? 
                     `${new Date(campaignData.start_date).toLocaleDateString()} - ${new Date(campaignData.end_date).toLocaleDateString()}` :
                     'No time limit'}
                  </span>
                </div>
              </CardContent>
            </Card>

            {error && (
              <div className="p-3 bg-red-50 border border-red-200 rounded-md">
                <p className="text-red-600 text-sm">{error}</p>
              </div>
            )}
          </div>
        )

      default:
        return null
    }
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        {children}
      </DialogTrigger>
      <DialogContent className="max-w-4xl max-h-[90vh] overflow-y-auto scrollbar-hide">
        <DialogHeader>
          <DialogTitle>Create Marketing Campaign</DialogTitle>
          <DialogDescription>
            Set up a new marketing campaign to deploy advertisements to your IoT devices.
          </DialogDescription>
        </DialogHeader>

        {/* Step Indicator */}
        <div className="flex items-center justify-between mb-6">
          {steps.map((step, index) => {
            const Icon = step.icon
            const isActive = index === currentStep
            const isCompleted = index < currentStep
            
            return (
              <div key={index} className="flex items-center">
                <div className={`
                  flex items-center justify-center w-10 h-10 rounded-full border-2 transition-colors
                  ${isActive ? 'border-blue-500 bg-blue-500 text-white' : 
                    isCompleted ? 'border-green-500 bg-green-500 text-white' : 
                    'border-gray-300 bg-white text-gray-400'}
                `}>
                  <Icon className="w-5 h-5" />
                </div>
                {index < steps.length - 1 && (
                  <div className={`
                    w-16 h-0.5 mx-2 transition-colors
                    ${isCompleted ? 'bg-green-500' : 'bg-gray-300'}
                  `} />
                )}
              </div>
            )
          })}
        </div>

        {/* Step Content */}
        <div className="mb-6">
          <h3 className="text-lg font-semibold mb-2">{steps[currentStep].title}</h3>
          <p className="text-muted-foreground mb-4">{steps[currentStep].description}</p>
          {renderStepContent()}
        </div>

        {/* Navigation */}
        <div className="flex justify-between">
          <Button
            variant="outline"
            onClick={handlePrevious}
            disabled={currentStep === 0}
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Previous
          </Button>

          <div className="flex gap-2">
            <Button variant="outline" onClick={handleClose}>
              Cancel
            </Button>
            
            {currentStep < steps.length - 1 ? (
              <Button
                onClick={handleNext}
                disabled={!validateCurrentStep()}
                className="text-white"
              >
                Next
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            ) : (
              <Button
                onClick={handleCreateAndDeploy}
                disabled={!validateCurrentStep() || loading}
                className="text-white"
              >
                {loading ? 'Deploying...' : 'Create & Deploy'}
              </Button>
            )}
          </div>
        </div>
      </DialogContent>
    </Dialog>
  )
}

export default CampaignWizard
