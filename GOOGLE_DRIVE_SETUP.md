# Google Drive Integration - Zero API Quota Solution

## Overview

This implementation uses **user's Google Drive storage** while **consuming ZERO API quota** for IoT device downloads. Videos are made completely public, allowing unlimited direct HTTP downloads without authentication.

## 🎯 Zero API Quota Strategy

### **API Quota Usage Breakdown:**
- ✅ **Upload Process**: Uses API quota (one-time per video)
- ✅ **Permission Setting**: Uses API quota (one-time per video)
- ❌ **IoT Downloads**: **ZERO API quota** (direct HTTP downloads)
- ❌ **IoT Listing**: **ZERO API quota** (served from our database)

### **How We Achieve Zero Download Quota:**
1. **Public File Permissions**: Files set to "anyone on internet can read"
2. **Direct URLs**: `https://drive.google.com/uc?export=download&id=FILE_ID`
3. **No Authentication**: IoT devices download via plain HTTP GET
4. **Google CDN**: Leverages Google's global content delivery network

## Architecture Flow

```
UPLOAD (Uses API Quota - One Time Only):
User → Frontend → Backend → Google OAuth → Google Drive API → Set Public Permissions → Store Public URL

DOWNLOAD (Zero API Quota - Unlimited):
IoT Device → Direct HTTP GET → Google CDN → Video File
```

## 📊 API Quota Comparison

| Operation | Traditional Approach | Our Zero-Quota Approach |
|-----------|---------------------|-------------------------|
| **Upload Video** | 1000 quota units | 1000 quota units (same) |
| **Set Permissions** | 100 quota units | 100 quota units (same) |
| **IoT Download** | 1 quota unit per download | **0 quota units** ✅ |
| **List Videos** | 1 quota unit per request | **0 quota units** ✅ |

### **Quota Savings Example:**
- **1000 IoT devices** downloading **10 videos each** daily
- **Traditional**: 10,000 quota units/day
- **Our approach**: **0 quota units/day** ✅

## Setup Instructions

### 1. Google Cloud Console Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select existing one
3. Enable the Google Drive API:
   - Go to "APIs & Services" > "Library"
   - Search for "Google Drive API"
   - Click "Enable"

4. Create OAuth 2.0 Credentials:
   - Go to "APIs & Services" > "Credentials"
   - Click "Create Credentials" > "OAuth 2.0 Client IDs"
   - Choose "Web application"
   - Add authorized redirect URIs:
     - `http://localhost:5173/auth/google/callback` (development)
     - `https://yourdomain.com/auth/google/callback` (production)

5. Copy the Client ID and Client Secret

### 2. Backend Configuration

1. Copy the environment file:
   ```bash
   cp api/.env.example api/.env
   ```

2. Update `api/.env` with your Google credentials:
   ```env
   GOOGLE_CLIENT_ID=your-client-id.apps.googleusercontent.com
   GOOGLE_CLIENT_SECRET=your-client-secret
   GOOGLE_REDIRECT_URI=http://localhost:5173/auth/google/callback
   ```

3. Install dependencies (already done):
   ```bash
   cd api
   uv add httpx
   ```

### 3. Database Migration

The new tables will be created automatically when you run the backend:
- `google_drive_tokens` - Stores user's Google OAuth tokens
- `advertisements` - Stores advertisement metadata and Google Drive links

### 4. Frontend Configuration

The frontend is already configured to use the environment variable `VITE_API_BASE_URL`.

## How It Works

### 1. Authorization Flow
1. User clicks "Upload Advertisement"
2. If not authorized, shows "Authorize Google Drive Access" button
3. Opens Google OAuth popup
4. User grants permissions
5. Callback handler exchanges code for tokens
6. Tokens stored in database

### 2. Upload Flow
1. User selects video file and fills form
2. Frontend uploads to backend with multipart form data
3. Backend gets valid Google access token (refreshes if needed)
4. Backend uploads file to user's Google Drive
5. Backend sets file permissions to "anyone with link can read"
6. Backend generates public download link
7. Backend stores advertisement metadata in database
8. Returns public link to frontend

### 3. IoT Device Access
- IoT devices can download videos directly using the public Google Drive links
- No API authentication required for downloads
- No rate limits for public file access
- High availability through Google's CDN

## API Endpoints

### Google OAuth
- `GET /google/auth-url` - Get OAuth authorization URL
- `POST /google/callback` - Handle OAuth callback

### Advertisements
- `POST /advertisements/upload` - Upload video to Google Drive
- `GET /advertisements` - List user's advertisements
- `DELETE /advertisements/{id}` - Delete advertisement

## Security Features

1. **State Parameter**: Prevents CSRF attacks during OAuth flow
2. **Token Refresh**: Automatically refreshes expired access tokens
3. **User Isolation**: Each user can only access their own files
4. **File Validation**: Validates file type and size limits
5. **Public Links Only**: Files are made public, no private access

## Benefits

1. **No Storage Costs**: Uses user's Google Drive storage
2. **No API Limits**: Public downloads don't count against quotas
3. **High Performance**: Google's global CDN for fast downloads
4. **Scalable**: Can handle large 8K video files
5. **Reliable**: Google Drive's 99.9% uptime SLA

## Testing

1. Start the backend server
2. Start the frontend development server
3. Navigate to `/advertisements`
4. Click "Upload Advertisement"
5. Authorize Google Drive access
6. Upload a test video file
7. Verify the public link works

## Production Considerations

1. Update redirect URI in Google Cloud Console
2. Set production environment variables
3. Consider implementing file cleanup for deleted advertisements
4. Monitor Google Drive API quotas
5. Implement proper error handling and user notifications

## Troubleshooting

### Common Issues

1. **"Google OAuth not configured"**
   - Check GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET in .env

2. **"Invalid redirect URI"**
   - Ensure redirect URI matches exactly in Google Cloud Console

3. **"Failed to refresh token"**
   - User needs to re-authorize (tokens can expire)

4. **"File upload failed"**
   - Check file size limits (10GB max)
   - Verify file type is video/*

### Debug Mode

Enable debug logging by setting environment variable:
```env
LOG_LEVEL=DEBUG
```
