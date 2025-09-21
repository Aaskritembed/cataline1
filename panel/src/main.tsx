import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router'
import './index.css'

// Import route components
import Home from './home.tsx'
import Login from './pages/Login.tsx'
// import Dashboard from './pages/Dashboard.tsx'
import Devices from './pages/Devices.tsx'
import Advertisements from './pages/Advertisements.tsx'
import MarketingCampaigns from './pages/MarketingCampaigns.tsx'
import GoogleCallback from './pages/GoogleCallback.tsx'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <div className="dark w-full h-full">
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/login" element={<Login />} />
          {/* <Route path="/dashboard" element={<Dashboard />} /> */}
          <Route path="/devices" element={<Devices />} />
          <Route path="/advertisements" element={<Advertisements />} />
          <Route path="/campaigns" element={<MarketingCampaigns />} />
          <Route path="/auth/google/callback" element={<GoogleCallback />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </div>
  </StrictMode>,
)
