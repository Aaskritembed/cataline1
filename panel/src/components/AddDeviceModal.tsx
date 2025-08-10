import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Save, Loader2, Cpu } from 'lucide-react'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { addDevice } from '../lib/deviceApi'
import {
  Form,
  FormField,
  FormItem,
  FormLabel,
  FormControl,
  FormMessage,
} from '@/components/ui/form'

// Form validation schema
const deviceSchema = z.object({
  deviceId: z.string().min(1, { message: 'Device ID is required' }),
  deviceName: z.string().min(1, { message: 'Device Name is required' }),
  address: z.string().min(1, { message: 'Address is required' }),
  uniqueIdentity: z.string().min(1, { message: 'Unique Identity is required' }),
  description: z.string().min(1, { message: 'Description is required' }),
})

type DeviceFormValues = z.infer<typeof deviceSchema>

interface AddDeviceModalProps {
  children?: React.ReactNode
  onDeviceAdded?: (device: any) => void
}

const AddDeviceModal = ({ children, onDeviceAdded }: AddDeviceModalProps) => {
  const [open, setOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const form = useForm<DeviceFormValues>({
    resolver: zodResolver(deviceSchema),
    defaultValues: {
      deviceId: '',
      deviceName: '',
      address: '',
      uniqueIdentity: '',
      description: '',
    },
  })

  const onSubmit = async (data: DeviceFormValues) => {
    setIsLoading(true)
    setError(null)

    try {
      // Get the access token from localStorage
      const token = localStorage.getItem('user_access_token')
      if (!token) {
        throw new Error('No access token found. Please log in again.')
      }

      // Call the API to add the device
      const newDevice = await addDevice(data, token)
      console.log('Device added successfully:', newDevice)

      // Call the callback to update the parent component
      if (onDeviceAdded) {
        onDeviceAdded(newDevice)
      }

      // Reset form and close modal on success
      form.reset()
      setOpen(false)

      // You could add a toast notification here
      console.log('Device added successfully!')

    } catch (err: any) {
      console.error('Error adding device:', err)

      // Handle specific error messages from the API
      if (err.response?.data?.detail) {
        setError(err.response.data.detail)
      } else if (err.message) {
        setError(err.message)
      } else {
        setError('Failed to add device. Please try again.')
      }
    } finally {
      setIsLoading(false)
    }
  }

  const handleOpenChange = (newOpen: boolean) => {
    setOpen(newOpen)
    if (!newOpen) {
      // Reset form when modal closes
      form.reset()
      setError(null)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        {children || (
          <Button className="w-full justify-start h-auto py-3 px-4" variant="outline">
            <Cpu className="w-4 h-4 mr-2 flex-shrink-0" />
            <span className="text-sm truncate">Add New Device</span>
          </Button>
        )}
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Add New Device</DialogTitle>
          <DialogDescription>
            Fill in the details below to register a new IoT device to your network.
          </DialogDescription>
        </DialogHeader>

        {/* Error Message */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-800 text-sm">{error}</p>
          </div>
        )}

        <Form {...form}>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4">
            {/* Device ID */}
            <FormField
              control={form.control}
              name="deviceId"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Device ID</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="e.g., DEV-001"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Device Name */}
            <FormField
              control={form.control}
              name="deviceName"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Device Name</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="e.g., Temperature Sensor"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Address */}
            <FormField
              control={form.control}
              name="address"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Address</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="e.g., Building A, Floor 2, Room 201"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Unique Identity */}
            <FormField
              control={form.control}
              name="uniqueIdentity"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Unique Identity</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="e.g., MAC address or serial number"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Description */}
            <FormField
              control={form.control}
              name="description"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Description</FormLabel>
                  <FormControl>
                    <Textarea
                      placeholder="Describe the device purpose, specifications, or any additional notes..."
                      className="min-h-[80px]"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Submit Buttons */}
            <div className="flex gap-3 pt-4">
              <Button
                type="submit"
                disabled={isLoading}
                className="flex items-center gap-2 text-white"
              >
                {isLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin text-white" />
                ) : (
                  <Save className="w-4 h-4 text-white" />
                )}
                {isLoading ? 'Adding...' : 'Add Device'}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={() => setOpen(false)}
                disabled={isLoading}
              >
                Cancel
              </Button>
            </div>
          </form>
        </Form>
      </DialogContent>
    </Dialog>
  )
}

export default AddDeviceModal
