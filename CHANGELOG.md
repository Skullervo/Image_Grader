# Changelog

All notable changes to the Medical Image Quality Rater project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2025-10-07

### Added
- 🏥 **Medical Image Quality Rater Platform**
  - Web-based CBCT image comparison system
  - Side-by-side image viewing with synchronized navigation
  - Advanced windowing and level controls

- 🔐 **User Authentication System**
  - User registration and login functionality
  - Individual user accounts with isolated data
  - Admin panel for user management
  - Secure session management

- 🎛️ **Advanced Image Processing**
  - DICOM file support with pydicom
  - Automatic Hounsfield Unit (HU) conversion
  - Optimized windowing for CBCT images (1000 HU center, 3000 HU width)
  - Real-time pixel value inspection with HU display

- 📊 **Comparison and Analytics**
  - Random anatomy selection for unbiased assessment
  - Comparison result tracking and statistics
  - User-specific results and session management
  - Data export functionality (JSON format)

- 🎲 **Smart Navigation**
  - Keyboard shortcuts for efficient comparison
  - Slice navigation with slider and arrow keys
  - Quick comparison buttons (1/2 keys)
  - Auto-anatomy randomization (Space key)

- 🐳 **Docker Deployment**
  - Complete Docker containerization
  - Docker Compose for easy deployment
  - Multi-platform support (Windows, Linux, macOS, WSL)
  - Automated setup scripts for different environments

- 🌐 **Cross-Platform Setup**
  - Windows native setup (`setup.bat`)
  - Linux/macOS setup (`setup.sh`)
  - WSL-specific setup (`setup-wsl.sh`)
  - Environment-based configuration with `.env` files

- 📱 **Responsive Design**
  - Bootstrap 5 UI framework
  - Mobile-friendly interface
  - Dark theme optimized for medical imaging
  - Professional medical application styling

- 🛠️ **Development Features**
  - Django 5.2 backend framework
  - PostgreSQL and SQLite database support
  - Static file management and optimization
  - Comprehensive error handling and logging

### Technical Details
- **Backend**: Django 5.2, Python 3.12
- **Frontend**: Bootstrap 5, JavaScript ES6+
- **Medical Imaging**: pydicom, Pillow (PIL)
- **Database**: SQLite (default), PostgreSQL (optional)
- **Deployment**: Docker, Docker Compose
- **Authentication**: Django built-in user system

### Security
- Environment variable-based configuration
- CSRF protection on all forms
- Secure user authentication and session handling
- Input validation and sanitization
- No sensitive data in repository

### Documentation
- Comprehensive README with quick start guide
- Detailed Docker setup documentation
- WSL-specific installation instructions
- Contributing guidelines and code standards
- Sample data structure documentation

---

## Release Notes

### Initial Release Features Summary:
✅ Complete CBCT image comparison platform  
✅ User authentication and data isolation  
✅ Docker-based deployment system  
✅ Cross-platform compatibility  
✅ Professional medical imaging interface  
✅ Automated setup for multiple environments  

This initial release provides a production-ready platform for medical image quality assessment with enterprise-level deployment capabilities.

---

*For older versions and detailed commit history, see the git log.*