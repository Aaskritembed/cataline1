import { useState } from 'react'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog'
import { Trash2, Loader2, AlertTriangle } from 'lucide-react'
import { deleteDevice, type Device } from '../lib/deviceApi'

interface DeleteDeviceModalProps {
  device: Device
  children?: React.ReactNode
  onDeviceDeleted?: (deviceId: number) => void
}

const DeleteDeviceModal = ({ device, children, onDeviceDeleted }: DeleteDeviceModalProps) => {
  const [open, setOpen] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const handleOpenChange = (newOpen: boolean) => {
    if (!newOpen) {
      setError(null)
    }
    setOpen(newOpen)
  }

  const handleDelete = async () => {
    try {
      setIsLoading(true)
      setError(null)

      const token = localStorage.getItem('user_access_token')
      if (!token) {
        throw new Error('No authentication token found')
      }

      await deleteDevice(device.id, token)
      
      // Call the callback to update the parent component
      if (onDeviceDeleted) {
        onDeviceDeleted(device.id)
      }

      setOpen(false)
    } catch (err: any) {
      console.error('Error deleting device:', err)
      if (err.response?.status === 401) {
        setError('Authentication failed. Please log in again.')
      } else if (err.response?.status === 404) {
        setError('Device not found.')
      } else {
        setError(err.response?.data?.detail || 'Failed to delete device. Please try again.')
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
      <DialogContent className="sm:max-w-[400px]">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2 text-red-600">
            <AlertTriangle className="w-5 h-5" />
            Delete Device
          </DialogTitle>
          <DialogDescription>
            Are you sure you want to delete this device? This action cannot be undone.
          </DialogDescription>
        </DialogHeader>

        {/* Device Info */}
        <div className="bg-muted p-4 rounded-lg space-y-2">
          <div className="flex justify-between">
            <span className="font-medium">Device Name:</span>
            <span>{device.device_name}</span>
          </div>
          <div className="flex justify-between">
            <span className="font-medium">Device ID:</span>
            <span className="font-mono text-sm">{device.device_id}</span>
          </div>
          <div className="flex justify-between">
            <span className="font-medium">Address:</span>
            <span className="text-sm">{device.address}</span>
          </div>
        </div>

        {/* Error Message */}
        {error && (
          <div className="p-3 bg-red-50 border border-red-200 rounded-lg">
            <p className="text-red-800 text-sm">{error}</p>
          </div>
        )}

        {/* Action Buttons */}
        <div className="flex gap-3 pt-4">
          <Button
            variant="destructive"
            onClick={handleDelete}
            disabled={isLoading}
            className="flex items-center gap-2"
          >
            {isLoading ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <Trash2 className="w-4 h-4" />
            )}
            {isLoading ? 'Deleting...' : 'Delete Device'}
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
      </DialogContent>
    </Dialog>
  )
}

export default DeleteDeviceModal
