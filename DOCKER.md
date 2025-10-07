# 🐳 Medical Image Quality Rater - Easy Setup

Easy containerized deployment for the Medical Image Quality Assessment Platform.

## 🚀 Super Quick Start (Recommended)

### 1. **Download and Extract**
```bash
# Download the application files to your computer
# Extract to a folder like: C:\medical-image-rater\
```

### 2. **Prepare Your DICOM Data**
Organize your DICOM files in this structure:
```
your-dicom-data/
└── VA/
    ├── H/              # Main category H
    │   ├── J/          # Sub category J
    │   │   ├── 1/      # Dataset 1 (DICOM files *.dcm)
    │   │   └── 2/      # Dataset 2 (DICOM files *.dcm)
    │   ├── R/          # Sub category R
    │   └── T/          # Sub category T
    └── K/              # Main category K
        ├── J/
        └── R/
```

### 3. **Easy Setup Script**

**Windows (PowerShell/CMD):**
```cmd
# Double-click setup.bat
# OR run in Command Prompt:
setup.bat
```

**Windows (WSL):**
```bash
# In WSL terminal (Ubuntu/Debian):
chmod +x setup-wsl.sh
./setup-wsl.sh
```

**Linux/Mac:**
```bash
# Make executable and run:
chmod +x setup.sh
./setup.sh
```

**What the setup script does:**
1. ✅ Creates configuration file (`.env`)
2. ✅ Asks you to set your DICOM data path
3. ✅ Builds the Docker container
4. ✅ Starts the application
5. ✅ Shows you the access URL

### 4. **Configure Your Data Path**
When prompted, edit the `.env` file:

**Windows (native):**
```
DICOM_DATA_PATH=C:\Users\YourName\Documents\DICOM_Data
```

**Windows (WSL):**
```
DICOM_DATA_PATH=/mnt/c/Users/YourName/Documents/DICOM_Data
```

**Linux/Mac:**
```
DICOM_DATA_PATH=/home/username/dicom_data
```

### 5. **Access the Application**
- **Web Interface**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin/
- **Default Login**: admin / admin123

## 🔧 Manual Setup (Advanced)

If you prefer manual control:

### 1. Create configuration
```bash
cp .env.example .env
# Edit .env file with your settings
```

### 2. Set your DICOM data path in `.env`:
```bash
DICOM_DATA_PATH=/path/to/your/dicom/data
```

### 3. Start with Docker Compose
```bash
docker-compose up -d
```

## 🐧 WSL (Windows Subsystem for Linux) Setup

WSL is an excellent way to run this application on Windows! Two options:

### Option 1: WSL + Docker Desktop (Recommended)
1. **Install Docker Desktop for Windows**
   - Download from: https://www.docker.com/products/docker-desktop
   - Enable WSL 2 integration in Docker Desktop settings

2. **Run in WSL terminal:**
```bash
# Navigate to project (from Windows drive)
cd /mnt/c/path/to/medical-image-rater

# Use WSL-optimized setup
chmod +x setup-wsl.sh
./setup-wsl.sh

# Set DICOM path in .env (use WSL format):
# DICOM_DATA_PATH=/mnt/c/Users/YourName/Documents/DICOM_Data
```

### Option 2: Native Docker in WSL
```bash
# Install Docker in WSL
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
newgrp docker

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Run setup
chmod +x setup-wsl.sh
./setup-wsl.sh
```

### WSL Path Examples:
- Windows C: drive → `/mnt/c/...`
- Windows D: drive → `/mnt/d/...`
- Example: `/mnt/c/Users/YourName/Documents/DICOM_Data`

### WSL Benefits:
- ✅ Better Docker performance than Windows
- ✅ Native Linux environment
- ✅ Access from both Windows and Linux
- ✅ Easy file sharing between Windows/WSL

## ⚙️ Configuration Options

### Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `AEC_RATER_DB_PATH` | `/app/sample_data` | Path to DICOM data inside container |
| `DJANGO_DEBUG` | `False` | Enable debug mode |
| `DJANGO_SECRET_KEY` | Generated | Django secret key |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1,0.0.0.0` | Allowed hosts |
| `DATABASE_URL` | `sqlite:///app/docker_db/db.sqlite3` | Database connection |
| `DJANGO_SUPERUSER_USERNAME` | `admin` | Initial admin username |
| `DJANGO_SUPERUSER_PASSWORD` | `admin123` | Initial admin password |
| `DJANGO_SUPERUSER_EMAIL` | `admin@example.com` | Initial admin email |

### Example with custom settings:
```bash
docker run -d \
  --name medical-rater \
  -p 8000:8000 \
  -v /my/dicom/data:/app/data \
  -v medical_rater_db:/app/docker_db \
  -e AEC_RATER_DB_PATH=/app/data \
  -e DJANGO_SUPERUSER_USERNAME=myuser \
  -e DJANGO_SUPERUSER_PASSWORD=mypassword \
  -e DJANGO_SECRET_KEY=your-secret-key \
  medical-image-rater
```

## 🔧 Development Setup

For development with auto-reload:
```bash
# Build development image
docker build -t medical-image-rater:dev .

# Run with volume mounting for live code changes
docker run -it \
  -p 8000:8000 \
  -v $(pwd):/app \
  -v /path/to/your/dicom/data:/app/data \
  -e AEC_RATER_DB_PATH=/app/data \
  -e DJANGO_DEBUG=True \
  medical-image-rater:dev
```

## 📊 Features

- ✅ **User Authentication**: Register and login system
- ✅ **Image Comparison**: Side-by-side DICOM image comparison
- ✅ **HU Conversion**: Automatic Hounsfield Unit conversion for CBCT
- ✅ **Windowing Controls**: Adjustable window center and width
- ✅ **Results Tracking**: User-specific comparison results
- ✅ **Data Export**: Export comparison data as JSON
- ✅ **Containerized**: Easy deployment with Docker

## 🗄️ Data Persistence

- **Database**: Stored in Docker volume `medical_rater_db`
- **DICOM Data**: Mount your external directory
- **Static Files**: Collected automatically

## 🛡️ Security Notes

**For Production:**
1. Change default admin password
2. Set strong `DJANGO_SECRET_KEY`
3. Configure proper `DJANGO_ALLOWED_HOSTS`
4. Use HTTPS reverse proxy (nginx/Apache)
5. Set `DJANGO_DEBUG=False`

## 🔍 Troubleshooting

### No DICOM data found
```
⚠️  AEC Rater DB not found at: /app/data
📁 You can set the path using environment variable: AEC_RATER_DB_PATH
🐳 For Docker: -v /your/data/path:/app/data -e AEC_RATER_DB_PATH=/app/data
```

**Solution**: Ensure your volume mount is correct and data structure matches required format.

### Application not accessible
- Check if port 8000 is available: `netstat -an | grep 8000`
- Verify container is running: `docker ps`
- Check logs: `docker logs medical-rater`

### Database issues
- Reset database: `docker volume rm medical_rater_db`
- Check permissions: Ensure Docker has access to mounted directories

## 📝 Support

For issues, please check:
1. Container logs: `docker logs <container-name>`
2. Data directory structure matches requirements
3. All required environment variables are set

Built with ❤️ for medical image quality assessment.