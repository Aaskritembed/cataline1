# Catiline - IoT Device Management Platform

A comprehensive IoT platform for managing smart devices and deploying digital advertisements/campaigns.

## Features

- **Device Management**: Register and monitor IoT devices with real-time status updates
- **Advertisement Management**: Upload and manage video advertisements
- **Marketing Campaigns**: Create and deploy campaigns to multiple devices
- **Real-time Communication**: MQTT-based communication with devices
- **User Authentication**: JWT-based authentication system
- **Web Dashboard**: Modern React-based admin panel
- **Docker Deployment**: Complete containerized solution

## Architecture

- **Backend**: FastAPI (Python) with PostgreSQL database
- **Frontend**: React + TypeScript + Vite
- **Message Broker**: Mosquitto MQTT
- **Database**: PostgreSQL
- **Deployment**: Docker + Docker Compose

## Quick Start

### Prerequisites

- Docker and Docker Compose
- At least 4GB RAM available
- Ports 5432, 1883, 8000, 5173 available

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd catiline
   ```

2. **Make scripts executable**
   ```bash
   chmod +x start.sh stop.sh
   ```

3. **Start the platform**
   ```bash
   ./start.sh
   ```

   This will:
   - Start PostgreSQL database
   - Start Mosquitto MQTT broker
   - Build and start the FastAPI backend
   - Build and start the React frontend

4. **Access the application**
   - **Frontend Panel**: http://localhost:5173
   - **API Documentation**: http://localhost:8000/docs
   - **API Health Check**: http://localhost:8000/

### Default Credentials

- **Email**: admin@iotdevices.com
- **Password**: iotadmin123

## Services

### Backend API (Port 8000)
- RESTful API for device and campaign management
- JWT authentication
- File upload handling
- MQTT integration
- PostgreSQL database

### Frontend Panel (Port 5173)
- React-based admin dashboard
- Device monitoring
- Campaign management
- Real-time updates

### PostgreSQL (Port 5432)
- Primary database for application data
- Persistent storage with Docker volumes

### Mosquitto MQTT (Port 1883)
- Message broker for device communication
- Topics for commands, responses, and status updates

## API Endpoints

### Authentication
- `POST /auth/register` - User registration
- `POST /auth/login` - User login
- `GET /auth/me` - Get current user info

### Devices
- `GET /devices` - List user devices
- `POST /devices` - Add new device
- `GET /devices/{id}` - Get device details
- `PUT /devices/{id}` - Update device
- `DELETE /devices/{id}` - Delete device

### Advertisements
- `POST /advertisements/upload` - Upload advertisement
- `GET /advertisements` - List advertisements
- `DELETE /advertisements/{id}` - Delete advertisement

### Campaigns
- `POST /campaigns` - Create campaign
- `GET /campaigns` - List campaigns
- `GET /campaigns/{id}` - Get campaign details
- `POST /campaigns/{id}/deploy` - Deploy campaign
- `DELETE /campaigns/{id}` - Delete campaign

### MQTT Management
- `GET /mqtt/status` - MQTT connection status
- `POST /mqtt/reconnect` - Reconnect MQTT

## Device Communication

Devices communicate with the platform via MQTT:

### Topics
- `catiline/devices/{device_id}/command` - Commands from API to device
- `catiline/devices/{device_id}/response` - Responses from device to API
- `catiline/devices/{device_id}/status` - Status updates from device

### Command Types
- `Scheduled` - Schedule advertisement playback
- `Main` - Set main advertisement
- `Delete` - Remove advertisement
- `Reload` - Reload device content
- `DeviceStatus` - Request device status

## Development

### Backend Development
```bash
cd api
uv sync
uv run uvicorn main:app --reload
```

### Frontend Development
```bash
cd panel
npm install
npm run dev
```

### Database Management
```bash
# Access PostgreSQL
docker exec -it catiline-postgres-1 psql -U catiline_user -d catiline

# View logs
docker-compose logs -f api
```

## Deployment

### Production Deployment

1. **Update environment variables**
   - Change `SECRET_KEY` to a secure random string
   - Configure proper database credentials
   - Set up domain names and SSL certificates

2. **Use production Docker Compose**
   ```bash
   docker-compose -f docker-compose.prod.yml up -d
   ```

3. **Set up reverse proxy** (nginx recommended)
   ```nginx
   server {
       listen 80;
       server_name your-domain.com;

       location / {
           proxy_pass http://localhost:5173;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }

       location /api {
           proxy_pass http://localhost:8000;
           proxy_set_header Host $host;
           proxy_set_header X-Real-IP $remote_addr;
       }
   }
   ```

## Troubleshooting

### Common Issues

1. **Port conflicts**
   - Ensure ports 5432, 1883, 8000, 5173 are available
   - Check with: `netstat -tulpn | grep :port`

2. **Database connection issues**
   - Wait for PostgreSQL to be healthy
   - Check logs: `docker-compose logs postgres`

3. **MQTT connection issues**
   - Verify Mosquitto is running
   - Check ACL configuration
   - Test with: `mosquitto_sub -t "test" -h localhost`

4. **File upload issues**
   - Check upload directory permissions
   - Verify file size limits

### Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f postgres
docker-compose logs -f mosquitto
```

## Security Considerations

- Change default admin password
- Use strong SECRET_KEY
- Configure firewall rules
- Enable SSL/TLS in production
- Regularly update Docker images
- Monitor MQTT traffic

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License.
