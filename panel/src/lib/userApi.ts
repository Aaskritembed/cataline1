import axios from "axios"

interface LoginForm {
    email: string, password: string
}

export const loginUser = async ({ email, password }: LoginForm) => {
    try {
        const response = await axios.post(`${import.meta.env.VITE_API_BASE_URL}/auth/login`, {
            email,
            password,
        });
        return response;
    } catch (error) {
        throw error;
    }
}