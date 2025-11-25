#!/bin/bash

# Catiline Startup Script
echo "🚀 Starting Catiline IoT Platform..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed."
    exit 1
fi

# Create necessary directories
echo "📁 Creating necessary directories..."
mkdir -p mosquitto/config
mkdir -p mosquitto/data
mkdir -p mosquitto/log
mkdir -p api/uploads

# Set proper permissions
echo "🔐 Setting permissions..."
chmod 755 mosquitto/config
chmod 755 mosquitto/data
chmod 755 mosquitto/log
chmod 755 api/uploads

# Start services
echo "🐳 Starting Docker services..."
if command -v docker-compose &> /dev/null; then
    docker-compose up -d
else
    docker compose up -d
fi

# Wait for services to be healthy
echo "⏳ Waiting for services to start..."
sleep 5

# Function to check service health with retries
check_service_health() {
    local service_name=$1
    local url=$2
    local max_attempts=30
    local attempt=1
    local wait_time=2

    echo "🔍 Checking $service_name..."
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f -s --max-time 5 "$url" > /dev/null 2>&1; then
            echo "✅ $service_name is running"
            return 0
        fi
        
        if [ $attempt -eq $max_attempts ]; then
            echo "❌ $service_name failed to start or is not responding after $max_attempts attempts"
            return 1
        fi
        
        echo "   Attempt $attempt/$max_attempts - waiting ${wait_time}s..."
        sleep $wait_time
        attempt=$((attempt + 1))
    done
    
    return 1
}

# Check service health
echo "🔍 Checking service health..."

# Check PostgreSQL
if docker ps | grep -q postgres; then
    echo "✅ PostgreSQL container is running"
else
    echo "❌ PostgreSQL container failed to start"
fi

# Check Mosquitto
if docker ps | grep -q mosquitto; then
    echo "✅ Mosquitto MQTT container is running"
else
    echo "❌ Mosquitto MQTT container failed to start"
fi

# Check API with retries
check_service_health "API" "http://localhost:8000/"
if [ $? -eq 0 ]; then
    echo "📚 API Documentation: http://localhost:8000/docs"
fi

# Check Frontend with retries
check_service_health "Frontend Panel" "http://localhost:5173"

echo ""
echo "🎉 Catiline IoT Platform startup complete!"
echo ""
echo "Access URLs:"
echo "  • Frontend Panel: http://localhost:5173"
echo "  • API Documentation: http://localhost:8000/docs"
echo "  • API Health Check: http://localhost:8000/"
echo ""
echo "Default Admin Credentials:"
echo "  • Email: admin@iotdevices.com"
echo "  • Password: iotadmin123"
echo ""
echo "To view logs: docker-compose logs -f"
echo "To stop services: docker-compose down"
