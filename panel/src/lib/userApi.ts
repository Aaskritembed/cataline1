import axios from "axios"

interface LoginForm {
    email: string, password: string
}

export const loginUser = async ({ email, password }: LoginForm) => {
    // Mock login for demo purposes when API is not available
    if (email === "admin@iotdevices.com" && password === "iotadmin123") {
        return {
            data: {
                access_token: "mock_access_token",
                refresh_token: "mock_refresh_token"
            }
        }
    } else {
        throw { response: { status: 400, data: { detail: "Invalid credentials" } } }
    }
}
