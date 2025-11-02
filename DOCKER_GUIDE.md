# Docker Setup Guide for NeuroGen AI Research System

This guide explains how to build and run the NeuroGen system using Docker.

## Prerequisites

- Docker (version 20.10 or higher)
- Docker Compose (version 1.29 or higher)
- API Keys:
  - `SERPAPI_API_KEY` (for Google Scholar searches)
  - `GROQ_API_KEY` (for LLM inference)

## Quick Start

### 1. Create Environment File

Create a `.env` file in the project root:

```env
SERPAPI_API_KEY=your_serpapi_key_here
GROQ_API_KEY=your_groq_key_here
```

Or set them directly in `docker-compose.yml` (not recommended for production).

### 2. Build and Run

```bash
# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

### 3. Access the API

- **API Base URL**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Health Check**: http://localhost:8000/api/v1/health

## Docker Commands

### Build Image
```bash
docker-compose build
```

### Run Container
```bash
docker-compose up
# or in detached mode
docker-compose up -d
```

### Stop Container
```bash
docker-compose down
```

### View Logs
```bash
docker-compose logs -f neurogen-api
```

### Restart Container
```bash
docker-compose restart
```

### Execute Commands in Container
```bash
docker-compose exec neurogen-api bash
```

### Rebuild After Code Changes
```bash
docker-compose up --build
```

## Volume Mounts

The following directories are persisted as volumes:

- `./data` → `/app/data` (database and persistent data)
- `./logs` → `/app/logs` (application logs)
- `./embeddings_cache` → `/app/embeddings_cache` (cached embeddings)

## Environment Variables

You can set environment variables in several ways:

1. **`.env` file** (recommended):
   ```env
   SERPAPI_API_KEY=your_key
   GROQ_API_KEY=your_key
   ```

2. **docker-compose.yml** (for local development):
   ```yaml
   environment:
     - SERPAPI_API_KEY=your_key
     - GROQ_API_KEY=your_key
   ```

3. **Command line**:
   ```bash
   SERPAPI_API_KEY=your_key GROQ_API_KEY=your_key docker-compose up
   ```

## Production Deployment

For production, consider:

1. **Use secrets management** instead of environment variables in docker-compose.yml
2. **Use a reverse proxy** (nginx/traefik) in front of the API
3. **Set up SSL/TLS** certificates
4. **Configure resource limits**:
   ```yaml
   services:
     neurogen-api:
       deploy:
         resources:
           limits:
             cpus: '2'
             memory: 4G
   ```
5. **Use a production-grade WSGI server** with multiple workers:
   ```dockerfile
   CMD ["gunicorn", "api.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]
   ```

## Troubleshooting

### Container won't start
```bash
# Check logs
docker-compose logs neurogen-api

# Check if port 8000 is already in use
netstat -an | grep 8000
```

### Database errors
```bash
# Remove old database and restart
rm -rf data/
docker-compose up --build
```

### Permission issues (Linux/Mac)
```bash
# Fix volume permissions
sudo chown -R $USER:$USER data/ logs/ embeddings_cache/
```

### Build fails
```bash
# Clean build
docker-compose down -v
docker system prune -f
docker-compose build --no-cache
```

## Development Mode

For development with hot-reload, you can modify the Dockerfile CMD:

```dockerfile
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

Or override in docker-compose.yml:

```yaml
services:
  neurogen-api:
    command: python -m uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
    volumes:
      - .:/app  # Mount entire codebase for live reload
```

## Health Checks

The container includes a health check that verifies the API is responding:

```bash
# Check health status
docker-compose ps
```

Healthy containers will show `(healthy)` status.

## Stopping and Cleaning Up

```bash
# Stop containers
docker-compose down

# Stop and remove volumes (⚠️ deletes data)
docker-compose down -v

# Remove images
docker-compose down --rmi all
```

