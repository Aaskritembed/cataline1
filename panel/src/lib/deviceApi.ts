import axios from "axios"

export interface DeviceFormData {
    deviceId: string
    deviceName: string
    address: string
    uniqueIdentity: string
    description: string
}

export interface Device {
    id: number
    device_id: string
    device_name: string
    address: string
    unique_identity: string
    description: string
    owner_id: number
    created_at: string
    updated_at: string
}

export const addDevice = async (deviceData: DeviceFormData, token: string): Promise<Device> => {
    try {
        const response = await axios.post(
            `${import.meta.env.VITE_API_BASE_URL}/devices`,
            {
                device_id: deviceData.deviceId,
                device_name: deviceData.deviceName,
                address: deviceData.address,
                unique_identity: deviceData.uniqueIdentity,
                description: deviceData.description,
            },
            {
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
            }
        );
        return response.data;
    } catch (error) {
        throw error;
    }
}

export const getDevices = async (token: string): Promise<Device[]> => {
    try {
        const response = await axios.get(
            `${import.meta.env.VITE_API_BASE_URL}/devices`,
            {
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
            }
        );
        return response.data;
    } catch (error) {
        throw error;
    }
}

export const getDeviceById = async (deviceId: number, token: string): Promise<Device> => {
    try {
        const response = await axios.get(
            `${import.meta.env.VITE_API_BASE_URL}/devices/${deviceId}`,
            {
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
            }
        );
        return response.data;
    } catch (error) {
        throw error;
    }
}

export interface DeviceUpdateData {
    device_name?: string
    address?: string
    description?: string
}

export const updateDevice = async (deviceId: number, updateData: DeviceUpdateData, token: string): Promise<Device> => {
    try {
        const response = await axios.put(
            `${import.meta.env.VITE_API_BASE_URL}/devices/${deviceId}`,
            updateData,
            {
                headers: {
                    'Authorization': `Bearer ${token}`,
                    'Content-Type': 'application/json',
                },
            }
        );
        return response.data;
    } catch (error) {
        throw error;
    }
}

export const deleteDevice = async (deviceId: number, token: string): Promise<void> => {
    try {
        await axios.delete(
            `${import.meta.env.VITE_API_BASE_URL}/devices/${deviceId}`,
            {
                headers: {
                    'Authorization': `Bearer ${token}`,
                },
            }
        );
    } catch (error) {
        throw error;
    }
}
