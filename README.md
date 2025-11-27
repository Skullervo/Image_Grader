# 🏥 Medical Image Quality Rater

A web-based platform for comparing medical image quality, specifically designed for CBCT (Cone Beam Computed Tomography) image assessment with user authentication and individual result tracking.

![Medical Image Rater](https://img.shields.io/badge/Django-5.2-green) ![Docker](https://img.shields.io/badge/Docker-Ready-blue) ![Python](https://img.shields.io/badge/Python-3.12-blue)

## ✨ Features

- 🔐 **User Authentication**: Secure registration and login system
- 📊 **Side-by-Side Comparison**: Compare CBCT images with intuitive interface
- 🎛️ **HU Windowing**: Automatic Hounsfield Unit conversion and windowing controls
- 📈 **Personal Results**: Track and export your comparison statistics
- 🎲 **Random Sampling**: Automated random anatomy selection for unbiased assessment
- 🐳 **Easy Deployment**: One-click Docker setup
- 📱 **Responsive Design**: Works on desktop and mobile devices

## 🚀 Quick Start

### Option 1: Easy Setup (Recommended)

**Windows:**
1. Download and extract the application
2. Double-click `setup.bat`
3. Follow the prompts to set your DICOM data path
4. Open http://localhost:8000

**Linux/Mac/WSL:**
1. Download and extract the application
2. **Docker setup**: `chmod +x setup.sh && ./setup.sh`
3. **OR Python setup**: `chmod +x setup-python.sh && ./setup-python.sh`
4. Follow the prompts to set your DICOM data path
5. Open http://localhost:8000

> 💡 **WSL Note**: For better performance, consider copying DICOM data to WSL filesystem instead of using `/mnt/c/` paths

### Option 2: Manual Docker Setup

```bash
# 1. Create configuration
cp .env.example .env

# 2. Edit .env file - set your DICOM data path:
# DICOM_DATA_PATH=/path/to/your/dicom/data

# 3. Start the application
docker-compose up -d

# 4. Access at http://localhost:8000
```

## 📁 DICOM Data Structure

Your DICOM data should be organized as follows:
```
your-dicom-data/
└── VA/
    ├── H/              # Main category H
    │   ├── J/          # Sub category J  
    │   │   ├── 1/      # Dataset 1 (DICOM files)
    │   │   └── 2/      # Dataset 2 (DICOM files)
    │   ├── R/          # Sub category R
    │   └── T/          # Sub category T
    └── K/              # Main category K
        ├── J/
        └── R/
```

## 🔐 Default Access

- **Web Interface**: http://localhost:8000
- **Admin Panel**: http://localhost:8000/admin/
- **Username**: admin
- **Password**: admin123

> ⚠️ **Change the default password in production!**

## � WSL Performance Tips

When running on Windows Subsystem for Linux (WSL):

- **Fast setup**: Use `setup-python.sh` for automatic installation
- **Performance**: Copy DICOM data to WSL filesystem for better speed:
  ```bash
  cp -r "/mnt/c/path/to/dicom/data" ~/medical_data/
  export AEC_RATER_DB_PATH="~/medical_data/AEC Rater DB"
  ```
- **WSL2**: Ensure you're using WSL2 for optimal performance
- **Cross-platform**: Access same data from both Windows and WSL

## �🛠️ Technical Details

- **Backend**: Django 5.2 with Python 3.12
- **Frontend**: Bootstrap 5 with responsive design
- **Medical Imaging**: DICOM support with pydicom
- **Database**: SQLite (default) or PostgreSQL
- **Deployment**: Docker & Docker Compose
- **Authentication**: Django built-in user system

## 📖 Detailed Documentation

- **[Docker Setup Guide](DOCKER.md)** - Complete deployment instructions
- **[Sample Data Structure](sample_data/README.md)** - Data organization requirements

### Option 3: Python Development Setup (Linux/Mac/WSL)

For users who prefer Python virtual environment over Docker:

```bash
# 1. Clone repository
git clone https://github.com/Skullervo/Medical-Image-Grader.git
cd Medical-Image-Grader

# 2. Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # Linux/Mac

# 3. Install dependencies
pip install -r requirements.txt

# 4. Create environment configuration
cp .env.example .env

# 5. Edit .env file to set your DICOM data path:
nano .env
# Set: DICOM_DATA_PATH=/path/to/your/dicom/data

# 6. Initialize database
python manage.py migrate

# 7. Create admin user (optional)
python manage.py createsuperuser

# 8. Run development server
python manage.py runserver 0.0.0.0:8000

# Access at http://localhost:8000
```

**Requirements:**
- Python 3.8+ (recommended 3.12)
- pip package manager
- Virtual environment support

## 🔧 Development

For development setup:
```bash
# Clone repository
git clone https://github.com/Skullervo/Medical-Image-Grader.git
cd Medical-Image-Grader

# Install dependencies
pip install -r requirements.txt

# Configure database
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run development server
python manage.py runserver
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🔧 Troubleshooting

### Common Issues

**Static files not loading (CSS/JS missing):**
- Ensure `DJANGO_DEBUG=True` in docker-compose.yml for development
- Check that static files are properly mapped in Docker volumes
- Verify web browser can access http://localhost:8000/static/css/style.css

**WSL Setup Issues:**
- **Path errors**: Use proper WSL paths like `/home/username/data` instead of `/mnt/c/`
- **Permission errors**: Ensure script has execute permissions: `chmod +x setup-wsl.sh`
- **Environment variables**: If paths contain spaces, use quotes: `AEC_RATER_DB_PATH="/path/with spaces"`

**Docker Problems:**
- **Port conflicts**: Stop other services using port 8000: `docker stop $(docker ps -q)`
- **Build failures**: Clear Docker cache: `docker system prune -a`
- **Volume permissions**: On Linux, ensure proper file ownership: `sudo chown -R $USER:$USER /path/to/data`

**DICOM Data Issues:**
- Verify directory structure matches expected format (VA/H/J/1/, VA/H/J/2/, etc.)
- Check file permissions allow reading DICOM files
- Test with sample data first before using production data

### Fresh Installation Test
To verify your setup works correctly:
```bash
# Clone to temporary location
git clone https://github.com/Skullervo/Medical-Image-Grader.git test-install
cd test-install

# Run setup (choose appropriate script)
./setup-wsl.sh    # For WSL/Linux
./setup.sh        # For native Linux/Mac  
setup.bat         # For Windows

# Should open working application at http://localhost:8000
```

## 🆘 Support

For issues and questions:
1. Check the [Docker Setup Guide](DOCKER.md)
2. Review the troubleshooting section above
3. Review the sample data structure
4. Create an issue in the repository

---

Built with ❤️ for medical image quality assessment