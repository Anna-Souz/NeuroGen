@echo off
REM Quick start script for Docker (Windows)

echo Building and starting NeuroGen AI Research System...
echo.

REM Create necessary directories
if not exist data mkdir data
if not exist logs mkdir logs
if not exist embeddings_cache mkdir embeddings_cache

REM Build and start
docker-compose up --build -d

echo.
echo Container started!
echo.
echo View logs: docker-compose logs -f
echo API Docs: http://localhost:8000/docs
echo Health: http://localhost:8000/api/v1/health
echo.
echo To stop: docker-compose down
pause

