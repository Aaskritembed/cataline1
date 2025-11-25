#!/bin/bash

# Catiline Stop Script
echo "🛑 Stopping Catiline IoT Platform..."

# Check if Docker Compose is available
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not available."
    exit 1
fi

# Stop services
echo "🐳 Stopping Docker services..."
if command -v docker-compose &> /dev/null; then
    docker-compose down
else
    docker compose down
fi

# Optional: Remove volumes (uncomment if you want to clean up data)
# echo "🧹 Removing volumes..."
# if command -v docker-compose &> /dev/null; then
#     docker-compose down -v
# else
#     docker compose down -v
# fi

echo "✅ Catiline IoT Platform stopped successfully!"
echo ""
echo "To start again: ./start.sh"
echo "To view logs: docker-compose logs"
