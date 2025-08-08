import { useState } from 'react'
import { Input } from '@/components/ui/input'
import { Button } from '@/components/ui/button'
// import { Label } from '@/components/ui/label'
import { useNavigate } from 'react-router'
import { Cpu, Wifi, Shield, User, Lock, Eye, EyeOff, Activity } from 'lucide-react'
import { z } from 'zod'
import { useForm } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import {
  Form,
  FormField,
  FormItem,
  FormLabel,
  FormControl,
  FormMessage,
} from '@/components/ui/form'
import { loginUser } from '@/lib/userApi'

const formSchema = z.object({
  email: z.string().email({ message: 'Invalid email address' }),
  password: z.string().min(8, { message: 'Password must be at least 8 characters' }),
})

type FormValues = z.infer<typeof formSchema>

const Login = () => {
  const [showPassword, setShowPassword] = useState(false)
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const navigate = useNavigate()

  const form = useForm<FormValues>({
    resolver: zodResolver(formSchema),
    defaultValues: {
      email: '',
      password: '',
    },
  })

  const onSubmit = async (data: FormValues) => {
    setIsLoading(true)
    setError(null)

    try {
      const response = await loginUser(data);
      const { access_token, refresh_token } = response.data
      localStorage.setItem('user_access_token', access_token)
      localStorage.setItem('user_refresh_token', refresh_token)

      form.reset()
      navigate('/dashboard')
    } catch (err: any) {
      console.log('Login error:', err);
      if (err.response?.status === 400) {
        setError(err.response.data?.detail || 'Invalid credentials')
      } else {
        setError('Something went wrong. Please try again.')
      }
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen relative overflow-hidden"
      style={{
        background:
          "linear-gradient(180deg, #D7EBEC 0%, #E5EDF4 50%, #D7EBEC 100%)",
      }}
    >
      {/* Animated Background */}
      {/* <div className="absolute inset-0 bg-gradient-to-br from-blue-50 via-indigo-50 to-purple-50">
        <div className="absolute inset-0 opacity-50" style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg width='60' height='60' viewBox='0 0 60 60' xmlns='http://www.w3.org/2000/svg'%3E%3Cg fill='none' fill-rule='evenodd'%3E%3Cg fill='%2362A7AE' fill-opacity='0.05'%3E%3Ccircle cx='30' cy='30' r='2'/%3E%3C/g%3E%3C/g%3E%3C/svg%3E")`
        }}></div>
      </div> */}

      {/* Floating Elements */}
      {/* <div className="absolute top-20 left-10 w-20 h-20 bg-gradient-to-r from-blue-400/20 to-purple-400/20 rounded-full blur-xl animate-pulse"></div>
      <div className="absolute bottom-20 right-10 w-32 h-32 bg-gradient-to-r from-indigo-400/20 to-pink-400/20 rounded-full blur-xl animate-pulse animation-delay-1000"></div>
      <div className="absolute top-1/2 left-1/4 w-16 h-16 bg-gradient-to-r from-teal-400/20 to-blue-400/20 rounded-full blur-lg animate-pulse animation-delay-600"></div> */}

      {/* Black Overlay */}
      {/* <div className="fixed inset-0 z-40 bg-black/30 data-[state=open]:animate-in data-[state=closed]:animate-out data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0"></div> */}

      <div className="relative z-50 w-full max-w-7xl mx-auto">
        <div className="flex flex-col md:flex-row items-center justify-center min-h-screen md:p-8">
          {/* Left Side - Logo and Content */}
          <div className="md:flex-1 md:flex md:flex-col md:items-center md:justify-center pt-4 pb-2 md:p-8 text-center">
            <div className="md:max-w-lg md:space-y-6">
              <div className="flex items-center justify-center space-x-3 md:mb-8">
                <div className="relative">
                  <div className="w-16 h-16 bg-gradient-to-r from-blue-500 to-purple-600 rounded-2xl flex items-center justify-center shadow-lg">
                    <Cpu className="w-8 h-8 text-white" />
                  </div>
                  <div className="absolute -top-1 -right-1 w-6 h-6 bg-green-500 rounded-full flex items-center justify-center">
                    <Wifi className="w-3 h-3 text-white" />
                  </div>
                </div>
                <div className="text-left">
                  <h1 className="text-2xl md:text-3xl font-bold animate-text-gradient">
                    IoT Manager
                  </h1>
                  <p className="text-xs md:text-sm text-gray-600 font-medium">Device Portal</p>
                </div>
              </div>

              {/* Welcome Message */}
              <div className="hidden md:block space-y-4">
                <h2 className="text-3xl font-bold text-[#2C3E50] leading-tight">
                  Welcome Back,{' '}
                  <span className="animate-text-gradient">Admin</span>
                </h2>
                <p className="text-lg text-[#5F6F81] leading-relaxed">
                  Access your IoT device management platform with real-time monitoring and control.
                </p>
              </div>

              {/* Features */}
              <div className="hidden md:grid grid-cols-1 gap-4 mt-6">
                <div className="flex items-center space-x-3 p-4 bg-white/50 backdrop-blur-sm rounded-xl border border-white/20">
                  <div className="w-10 h-10 bg-blue-100 rounded-lg flex items-center justify-center">
                    <Activity className="w-5 h-5 text-blue-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">Real-time Monitoring</h3>
                    <p className="text-sm text-[#6C7A89]">Monitor device status and performance in real-time</p>
                  </div>
                </div>

                <div className="flex items-center space-x-3 p-4 bg-white/50 backdrop-blur-sm rounded-xl border border-white/20">
                  <div className="w-10 h-10 bg-green-100 rounded-lg flex items-center justify-center">
                    <Shield className="w-5 h-5 text-green-600" />
                  </div>
                  <div>
                    <h3 className="font-semibold text-gray-900">Secure & Encrypted</h3>
                    <p className="text-sm text-[#6C7A89]">Your IoT device data is protected with enterprise-grade security</p>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Right Side - Login Form */}
          <div className="md:flex-1 md:flex md:items-center md:justify-center p-6 md:p-8">
            <div className="w-full max-w-md">
              <div
                className="p-6 md:p-8 overflow-hidden rounded-2xl md:rounded-3xl"
                style={{
                  background: "rgba(255, 255, 255, 0.12)",
                  backdropFilter: "blur(20px)",
                  WebkitBackdropFilter: "blur(20px)",
                  border: "1px solid rgba(255, 255, 255, 0.25)",
                  boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.4), 0 0 100px rgba(98, 167, 174, 0.3)",
                }}
              >
                <div className="text-center mb-6 md:mb-8">
                  <h2 className="md:hidden text-xl font-bold text-[#2C3E50] mb-2">
                    Welcome Back
                  </h2>
                  <p className="md:hidden text-[#6C7A89] text-sm">
                    Sign in to access your IoT device management platform
                  </p>
                  <h3 className="hidden md:block text-2xl font-bold text-[#2C3E50] mb-2">
                    Sign In to Your Dashboard
                  </h3>
                  <p className="hidden md:block text-[#6C7A89]">
                    Access your IoT device management platform
                  </p>
                </div>

                <Form {...form}>
                  <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-6">
                    <FormField
                      control={form.control}
                      name="email"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-sm font-medium text-[#2C3E50] flex items-center space-x-2">
                            <User className="w-4 h-4" />
                            <span>Email Address</span>
                          </FormLabel>
                          <FormControl>
                            <Input
                              placeholder="admin@iotdevices.com"
                              className="w-full pl-4 pr-4 py-3 border-0 rounded-xl focus:ring-2 focus:ring-[#62A7AE]/50 transition-all duration-300 bg-white/95 text-[#2C3E50] placeholder:text-[#B0BEC5]"
                              {...field}
                            />
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    <FormField
                      control={form.control}
                      name="password"
                      render={({ field }) => (
                        <FormItem>
                          <FormLabel className="text-sm font-medium text-[#2C3E50] flex items-center space-x-2">
                            <Lock className="w-4 h-4" />
                            <span>Password</span>
                          </FormLabel>
                          <FormControl>
                            <div className="relative">
                              <Input
                                type={showPassword ? 'text' : 'password'}
                                placeholder="Enter your password"
                                className="w-full pl-4 pr-12 py-3 border-0 rounded-xl focus:ring-2 focus:ring-[#62A7AE]/50 transition-all duration-300 bg-white/95 text-gray-800"
                                {...field}
                              />
                              <button
                                type="button"
                                onClick={() => setShowPassword(!showPassword)}
                                className="absolute right-3 top-1/2 transform -translate-y-1/2 text-gray-400 hover:text-gray-600 transition-colors"
                              >
                                {showPassword ? <EyeOff className="w-5 h-5" /> : <Eye className="w-5 h-5" />}
                              </button>
                            </div>
                          </FormControl>
                          <FormMessage />
                        </FormItem>
                      )}
                    />

                    {error && (
                      <p className="text-sm text-red-600 text-center">{error}</p>
                    )}

                    <Button
                      type="submit"
                      className="w-full py-3 text-base bg-[#62A7AE] hover:bg-[#4a8a92] text-white font-semibold rounded-xl transition-all duration-300 hover:scale-105"
                      size="lg"
                      disabled={isLoading}
                    >
                      {isLoading ? (
                        <div className="flex items-center space-x-2">
                          <div className="w-5 h-5 border-2 border-black/30 border-t-black rounded-full animate-spin"></div>
                          <span>Signing In...</span>
                        </div>
                      ) : (
                        <div className="flex items-center space-x-2">
                          <span>Access Dashboard</span>
                          <Cpu className="w-5 h-5" />
                        </div>
                      )}
                    </Button>
                  </form>
                </Form>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}

export default Login
        