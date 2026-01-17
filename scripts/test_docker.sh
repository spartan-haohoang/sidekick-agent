#!/bin/bash
# Test Docker container for Sidekick Agent

set -e

echo "🧪 Testing Sidekick Agent Docker container..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "⚠️  .env file not found. Creating from template..."
    cp .env.example .env
    echo "⚠️  Please add your OPENAI_API_KEY to .env before running"
fi

# Build the image
echo "🔨 Building Docker image..."
docker-compose build

# Start the container in detached mode
echo "🚀 Starting container..."
docker-compose up -d

# Wait for container to be ready
echo "⏳ Waiting for container to be ready..."
sleep 10

# Check container status
echo "📊 Container status:"
docker-compose ps

# Check logs
echo "📋 Recent logs:"
docker-compose logs --tail=50

# Check health
echo "🏥 Health check:"
if curl -f http://localhost:8501/_stcore/health 2>/dev/null; then
    echo "✅ Container is healthy!"
else
    echo "⚠️  Health check failed, but container may still be starting..."
fi

echo ""
echo "To view logs: docker-compose logs -f"
echo "To stop: docker-compose down"
