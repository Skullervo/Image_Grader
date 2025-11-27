#!/bin/bash

echo "🐧 Medical Image Quality Rater - WSL Setup"
echo "=========================================="

# Check if running in WSL
if grep -qEi "(Microsoft|WSL)" /proc/version &> /dev/null; then
    echo "✅ WSL environment detected"
    WSL_ENV=true
else
    echo "ℹ️  Standard Linux environment"
    WSL_ENV=false
fi

# Check Docker installation
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found!"
    echo ""
    if [ "$WSL_ENV" = true ]; then
        echo "📝 WSL Docker Setup Options:"
        echo "   Option 1 (Recommended): Install Docker Desktop for Windows"
        echo "   - Download from: https://www.docker.com/products/docker-desktop"
        echo "   - Enable WSL 2 integration in Docker Desktop settings"
        echo ""
        echo "   Option 2: Install Docker directly in WSL:"
        echo "   curl -fsSL https://get.docker.com -o get-docker.sh"
        echo "   sudo sh get-docker.sh"
        echo "   sudo usermod -aG docker \$USER"
        echo "   newgrp docker"
    else
        echo "Install Docker: curl -fsSL https://get.docker.com -o get-docker.sh && sudo sh get-docker.sh"
    fi
    echo ""
    echo "Please install Docker and run this script again."
    exit 1
fi

# Check Docker Compose
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose not found!"
    echo "Installing Docker Compose..."
    sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
    sudo chmod +x /usr/local/bin/docker-compose
    echo "✅ Docker Compose installed"
fi

# Check if Docker daemon is running
if ! docker info &> /dev/null; then
    echo "❌ Docker daemon not running!"
    if [ "$WSL_ENV" = true ]; then
        echo "💡 WSL Tips:"
        echo "   - Make sure Docker Desktop is running on Windows"
        echo "   - Check WSL integration is enabled in Docker Desktop settings"
        echo "   - Or start Docker service: sudo service docker start"
    else
        echo "Start Docker: sudo systemctl start docker"
    fi
    exit 1
fi

echo "✅ Docker is ready"

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating configuration file..."
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo ""
    echo "⚠️  IMPORTANT: Please edit the .env file to set your DICOM data path!"
    echo ""
    if [ "$WSL_ENV" = true ]; then
        echo "📁 WSL Path Examples:"
        echo "   Windows C: drive  → /mnt/c/..."
        echo "   Windows D: drive  → /mnt/d/..."
        echo "   Example: DICOM_DATA_PATH=/mnt/c/Users/YourName/Documents/DICOM_Data"
    else
        echo "📁 Linux Path Example:"
        echo "   DICOM_DATA_PATH=/home/username/dicom_data"
    fi
    echo ""
    echo "📖 See DOCKER.md for detailed instructions"
    echo ""
    read -p "Press Enter when you have configured .env file..."
fi

# Check if AEC_RATER_DB_PATH is still default
if grep -q "AEC_RATER_DB_PATH=./sample_data" .env; then
    echo "⚠️  WARNING: You are using sample data path!"
    echo "   Current setting: AEC_RATER_DB_PATH=./sample_data"
    echo ""
    if [ "$WSL_ENV" = true ]; then
        echo "   For WSL, use Windows paths like:"
        echo "   AEC_RATER_DB_PATH=/mnt/c/Users/YourName/Documents/DICOM_Data"
    fi
    echo ""
    read -p "Continue with sample data? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Please edit .env file and run this script again."
        exit 1
    fi
fi

# Create docker directories
echo "📁 Creating Docker directories..."
mkdir -p docker_data/db docker_data/static

# Load environment variables
echo "🔧 Loading configuration..."
set -a
source .env
set +a

# Check if data directory exists (handle WSL paths)
if [ ! -d "$AEC_RATER_DB_PATH" ]; then
    echo "❌ ERROR: DICOM data directory not found: $AEC_RATER_DB_PATH"
    echo ""
    if [ "$WSL_ENV" = true ]; then
        echo "💡 WSL Troubleshooting:"
        echo "   - Windows C: drive paths should start with /mnt/c/"
        echo "   - Check that the Windows path exists"
        echo "   - Example: /mnt/c/Users/YourName/Documents/DICOM_Data"
        echo "   - You can access this in Windows Explorer at: \\\\wsl\$\\Ubuntu\\home\\username\\project"
    fi
    echo ""
    echo "Please check your .env file and ensure the AEC_RATER_DB_PATH points to a valid directory."
    exit 1
fi

echo "✅ Data directory found: $AEC_RATER_DB_PATH"

# Build and start
echo "🐳 Building Docker image..."
docker-compose build

echo "🚀 Starting Medical Image Rater..."
docker-compose up -d

# Wait for service to be ready
echo "⏳ Waiting for service to start..."
sleep 15

# Check if service is running
if curl -f http://localhost:${PORT:-8000} >/dev/null 2>&1; then
    echo ""
    echo "🎉 SUCCESS! Medical Image Rater is running in WSL!"
    echo ""
    echo "🌐 Access the application:"
    echo "   From Windows: http://localhost:${PORT:-8000}"
    echo "   From WSL:     http://localhost:${PORT:-8000}"
    echo "   Admin Panel:  http://localhost:${PORT:-8000}/admin/"
    echo ""
    echo "🔐 Admin credentials:"
    echo "   Username: ${ADMIN_USERNAME:-admin}"
    echo "   Password: ${ADMIN_PASSWORD:-admin123}"
    echo ""
    if [ "$WSL_ENV" = true ]; then
        echo "💡 WSL Tips:"
        echo "   - You can access this from Windows browser too!"
        echo "   - Project files: \\\\wsl\$\\Ubuntu\\home\\username\\project"
        echo "   - Stop: docker-compose down"
        echo "   - Logs: docker-compose logs -f"
    fi
    echo ""
else
    echo "❌ ERROR: Service failed to start properly"
    echo "📊 Check logs: docker-compose logs"
    if [ "$WSL_ENV" = true ]; then
        echo "💡 WSL Debugging:"
        echo "   - Check Docker Desktop is running"
        echo "   - Verify WSL integration enabled"
        echo "   - Check port 8000 isn't blocked"
    fi
fi