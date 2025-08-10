import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Textarea } from '@/components/ui/textarea'
import { Label } from '@/components/ui/label'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Save, Loader2 } from 'lucide-react'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { updateDevice, type Device, type DeviceUpdateData } from '../lib/deviceApi'
import {
  Form,
  FormField,
  FormItem,
  FormLabel,
  FormControl,
  FormMessage,
} from '@/components/ui/form'

const deviceUpdateSchema = z.object({
  device_name: z.string().min(1, 'Device name is required').max(100, 'Device name too long'),
  address: z.string().min(1, 'Address is required').max(200, 'Address too long'),
  description: z.string().min(1, 'Description is required').max(500, 'Description too long'),
})

type DeviceUpdateFormValues = z.infer<typeof deviceUpdateSchema>

interface EditDeviceModalProps {
  device: Device
  children?: React.ReactNode
  onDeviceUpdated?: (updatedDevice: Device) => void
}

const EditDeviceModal = ({ device, children, onDeviceUpdated }: EditDeviceModalProps) => {
  const [open, setOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const form = useForm<DeviceUpdateFormValues>({
    resolver: zodResolver(deviceUpdateSchema),
    defaultValues: {
      device_name: device.device_name,
      address: device.address,
      description: device.description,
    },
  })

  const handleOpenChange = (newOpen: boolean) => {
    if (!newOpen) {
      form.reset()
      setError(null)
    }
    setOpen(newOpen)
  }

  const onSubmit = async (values: DeviceUpdateFormValues) => {
    try {
      setIsLoading(true)
      setError(null)

      const token = localStorage.getItem('user_access_token')
      if (!token) {
        throw new Error('No authentication token found')
      }

      const updateData: DeviceUpdateData = {
        device_name: values.device_name,
        address: values.address,
        description: values.description,
      }

      const updatedDevice = await updateDevice(device.id, updateData, token)
      
      // Call the callback to update the parent component
      if (onDeviceUpdated) {
        onDeviceUpdated(updatedDevice)
      }

      setOpen(false)
      form.reset()
    } catch (err: any) {
      console.error('Error updating device:', err)
      if (err.response?.status === 401) {
        setError('Authentication failed. Please log in again.')
      } else if (err.response?.status === 404) {
        setError('Device not found.')
      } else {
        setError(err.response?.data?.detail || 'Failed to update device. Please try again.')
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <Dialog open={open} onOpenChange={handleOpenChange}>
      <DialogTrigger asChild>
        {children}
      </DialogTrigger>
      <DialogContent className="sm:max-w-[500px] max-h-[90vh] overflow-y-auto">
        <DialogHeader>
          <DialogTitle>Edit Device</DialogTitle>
          <DialogDescription>
            Update the details for {device.device_name} ({device.device_id}).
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
            {/* Device Name */}
            <FormField
              control={form.control}
              name="device_name"
              render={({ field }) => (
                <FormItem>
                  <FormLabel>Device Name</FormLabel>
                  <FormControl>
                    <Input
                      placeholder="Enter device name"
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
                      placeholder="Enter device address"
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
                      placeholder="Enter device description"
                      className="min-h-[100px]"
                      {...field}
                      disabled={isLoading}
                    />
                  </FormControl>
                  <FormMessage />
                </FormItem>
              )}
            />

            {/* Read-only fields */}
            <div className="space-y-2">
              <Label className="text-sm font-medium text-muted-foreground">Device ID (Read-only)</Label>
              <Input value={device.device_id} disabled className="bg-muted" />
            </div>

            <div className="space-y-2">
              <Label className="text-sm font-medium text-muted-foreground">Unique Identity (Read-only)</Label>
              <Input value={device.unique_identity} disabled className="bg-muted" />
            </div>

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
                {isLoading ? 'Updating...' : 'Update Device'}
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

export default EditDeviceModal
