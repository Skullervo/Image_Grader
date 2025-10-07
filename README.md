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

**Linux/Mac:**
1. Download and extract the application
2. Run `chmod +x setup.sh && ./setup.sh`
3. Follow the prompts to set your DICOM data path
4. Open http://localhost:8000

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

## 🛠️ Technical Details

- **Backend**: Django 5.2 with Python 3.12
- **Frontend**: Bootstrap 5 with responsive design
- **Medical Imaging**: DICOM support with pydicom
- **Database**: SQLite (default) or PostgreSQL
- **Deployment**: Docker & Docker Compose
- **Authentication**: Django built-in user system

## 📖 Detailed Documentation

- **[Docker Setup Guide](DOCKER.md)** - Complete deployment instructions
- **[Sample Data Structure](sample_data/README.md)** - Data organization requirements

## 🔧 Development

For development setup:
```bash
# Clone repository
git clone <repository-url>
cd medical-image-rater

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

## 🆘 Support

For issues and questions:
1. Check the [Docker Setup Guide](DOCKER.md)
2. Review the sample data structure
3. Create an issue in the repository

---

Built with ❤️ for medical image quality assessment