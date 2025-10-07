#!/bin/bash

echo "🏥 Medical Image Quality Rater - Setup"
echo "====================================="

# Check if .env exists
if [ ! -f .env ]; then
    echo "📝 Creating configuration file..."
    cp .env.example .env
    echo "✅ Created .env file from template"
    echo ""
    echo "⚠️  IMPORTANT: Please edit the .env file to set your DICOM data path!"
    echo ""
    echo "📁 Open .env file and change this line:"
    echo "   DICOM_DATA_PATH=./sample_data"
    echo "   to point to your actual DICOM data directory"
    echo ""
    echo "📖 See DOCKER.md for detailed instructions"
    echo ""
    read -p "Press Enter when you have configured .env file..."
fi

# Check if DICOM_DATA_PATH is still default
if grep -q "DICOM_DATA_PATH=./sample_data" .env; then
    echo "⚠️  WARNING: You are using sample data path!"
    echo "   Current setting: DICOM_DATA_PATH=./sample_data"
    echo ""
    echo "   To use your own DICOM data:"
    echo "   1. Edit .env file"
    echo "   2. Change DICOM_DATA_PATH to your data directory"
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
export $(cat .env | grep -v '^#' | xargs)

# Check if data directory exists
if [ ! -d "$DICOM_DATA_PATH" ]; then
    echo "❌ ERROR: DICOM data directory not found: $DICOM_DATA_PATH"
    echo ""
    echo "Please check your .env file and ensure the DICOM_DATA_PATH points to a valid directory."
    exit 1
fi

echo "✅ Data directory found: $DICOM_DATA_PATH"

# Build and start
echo "🐳 Building Docker image..."
docker-compose build

echo "🚀 Starting Medical Image Rater..."
docker-compose up -d

# Wait for service to be ready
echo "⏳ Waiting for service to start..."
sleep 10

# Check if service is running
if curl -f http://localhost:${PORT:-8000} >/dev/null 2>&1; then
    echo ""
    echo "🎉 SUCCESS! Medical Image Rater is running!"
    echo ""
    echo "🌐 Access the application:"
    echo "   Web Interface: http://localhost:${PORT:-8000}"
    echo "   Admin Panel:   http://localhost:${PORT:-8000}/admin/"
    echo ""
    echo "🔐 Admin credentials:"
    echo "   Username: ${ADMIN_USERNAME:-admin}"
    echo "   Password: ${ADMIN_PASSWORD:-admin123}"
    echo ""
    echo "📊 To view logs:"
    echo "   docker-compose logs -f"
    echo ""
    echo "🛑 To stop:"
    echo "   docker-compose down"
else
    echo "❌ ERROR: Service failed to start properly"
    echo "📊 Check logs: docker-compose logs"
fi