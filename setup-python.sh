#!/bin/bash

# Medical Image Quality Rater - Python Setup Script
# For Linux/Mac users who prefer Python virtual environment over Docker

echo "🐍 Medical Image Quality Rater - Python Setup"
echo "=============================================="

# Check if we're in the right directory
if [[ ! -f "manage.py" ]]; then
    echo "❌ Error: manage.py not found. Please run this script from the project root directory."
    exit 1
fi

# Check Python version
echo "🔍 Checking Python installation..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8+ first."
    echo "   Ubuntu/Debian: sudo apt install python3 python3-pip python3-venv"
    echo "   CentOS/RHEL: sudo yum install python3 python3-pip"
    echo "   macOS: brew install python3"
    exit 1
fi

PYTHON_VERSION=$(python3 -c 'import sys; print(".".join(map(str, sys.version_info[:2])))')
echo "✅ Python $PYTHON_VERSION found"

# Check if Python version is 3.8+
if python3 -c 'import sys; exit(0 if sys.version_info >= (3, 8) else 1)'; then
    echo "✅ Python version is compatible"
else
    echo "❌ Python 3.8+ required. Current version: $PYTHON_VERSION"
    exit 1
fi

# Check pip
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is not installed. Please install pip first."
    exit 1
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
if [[ -d ".venv" ]]; then
    echo "📁 Virtual environment already exists"
    read -p "Do you want to recreate it? (y/N): " recreate
    if [[ $recreate =~ ^[Yy]$ ]]; then
        rm -rf .venv
        python3 -m venv .venv
    fi
else
    python3 -m venv .venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source .venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📋 Installing Python dependencies..."
if [[ -f "requirements.txt" ]]; then
    pip install -r requirements.txt
    if [[ $? -eq 0 ]]; then
        echo "✅ Dependencies installed successfully"
    else
        echo "❌ Failed to install dependencies"
        exit 1
    fi
else
    echo "❌ requirements.txt not found"
    exit 1
fi

# Create .env file if it doesn't exist
if [[ ! -f ".env" ]]; then
    echo "⚙️ Creating environment configuration..."
    if [[ -f ".env.example" ]]; then
        cp .env.example .env
        echo "📝 Created .env from .env.example"
    else
        # Create basic .env
        cat > .env << EOF
DEBUG=True
SECRET_KEY=django-insecure-change-this-in-production
ALLOWED_HOSTS=localhost,127.0.0.1,0.0.0.0
DATABASE_URL=sqlite:///db.sqlite3
DICOM_DATA_PATH=./mri_images
EOF
        echo "📝 Created basic .env file"
    fi
    
    # Ask for DICOM data path
    echo ""
    echo "🏥 DICOM Data Configuration"
    echo "=========================="
    echo "Enter the full path to your DICOM data directory."
    echo "Example: /home/user/medical_data or /Users/user/dicom_images"
    echo ""
    read -p "DICOM data path (or press Enter for default './mri_images'): " dicom_path
    
    if [[ -n "$dicom_path" ]]; then
        # Update DICOM_DATA_PATH in .env
        if [[ "$OSTYPE" == "darwin"* ]]; then
            # macOS
            sed -i '' "s|DICOM_DATA_PATH=.*|DICOM_DATA_PATH=$dicom_path|" .env
        else
            # Linux
            sed -i "s|DICOM_DATA_PATH=.*|DICOM_DATA_PATH=$dicom_path|" .env
        fi
        echo "✅ DICOM data path set to: $dicom_path"
        
        # Check if path exists
        if [[ ! -d "$dicom_path" ]]; then
            echo "⚠️ Warning: DICOM data directory does not exist: $dicom_path"
            echo "   You can create it later or change the path in .env file"
        fi
    else
        echo "✅ Using default DICOM data path: ./mri_images"
    fi
else
    echo "✅ .env file already exists"
fi

# Run database migrations
echo "🗄️ Setting up database..."
python manage.py migrate
if [[ $? -eq 0 ]]; then
    echo "✅ Database migrations completed"
else
    echo "❌ Database migration failed"
    exit 1
fi

# Ask about creating superuser
echo ""
echo "👤 Admin User Setup"
echo "=================="
read -p "Do you want to create an admin user now? (y/N): " create_admin

if [[ $create_admin =~ ^[Yy]$ ]]; then
    echo "Creating admin user..."
    python manage.py createsuperuser
fi

# Success message
echo ""
echo "🎉 Setup completed successfully!"
echo "================================"
echo ""
echo "To start the application:"
echo "1. Activate virtual environment: source .venv/bin/activate"
echo "2. Start server: python manage.py runserver 0.0.0.0:8000"
echo "3. Open browser: http://localhost:8000"
echo ""
echo "To deactivate virtual environment: deactivate"
echo ""
echo "📝 Configuration file: .env"
echo "🗄️ Database file: db.sqlite3"
echo ""

# Ask if user wants to start the server now
read -p "Do you want to start the server now? (y/N): " start_server

if [[ $start_server =~ ^[Yy]$ ]]; then
    echo "🚀 Starting development server..."
    echo "Press Ctrl+C to stop the server"
    echo ""
    python manage.py runserver 0.0.0.0:8000
fi