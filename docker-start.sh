#!/bin/bash
# Quick start script for Docker

echo "🐳 Building and starting NeuroGen AI Research System..."
echo ""

# Create necessary directories
mkdir -p data logs embeddings_cache

# Build and start
docker-compose up --build -d

echo ""
echo "✅ Container started!"
echo ""
echo "📊 View logs: docker-compose logs -f"
echo "🌐 API Docs: http://localhost:8000/docs"
echo "❤️  Health: http://localhost:8000/api/v1/health"
echo ""
echo "To stop: docker-compose down"

