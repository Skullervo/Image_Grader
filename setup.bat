@echo off
title Medical Image Quality Rater - Setup

echo.
echo 🏥 Medical Image Quality Rater - Setup
echo =====================================

:: Check if .env exists
if not exist .env (
    echo 📝 Creating configuration file...
    copy .env.example .env >nul
    echo ✅ Created .env file from template
    echo.
    echo ⚠️  IMPORTANT: Please edit the .env file to set your DICOM data path!
    echo.
    echo 📁 Open .env file and change this line:
    echo    DICOM_DATA_PATH=./sample_data
    echo    to point to your actual DICOM data directory
    echo.
    echo 📖 See DOCKER.md for detailed instructions
    echo.
    pause
)

:: Check if DICOM_DATA_PATH is still default
findstr /C:"DICOM_DATA_PATH=./sample_data" .env >nul
if %errorlevel%==0 (
    echo ⚠️  WARNING: You are using sample data path!
    echo    Current setting: DICOM_DATA_PATH=./sample_data
    echo.
    echo    To use your own DICOM data:
    echo    1. Edit .env file
    echo    2. Change DICOM_DATA_PATH to your data directory
    echo.
    set /p continue="Continue with sample data? (y/N): "
    if /i not "%continue%"=="y" (
        echo Please edit .env file and run this script again.
        pause
        exit /b 1
    )
)

:: Create docker directories
echo 📁 Creating Docker directories...
if not exist docker_data\db mkdir docker_data\db
if not exist docker_data\static mkdir docker_data\static

:: Load PORT from .env (basic parsing)
for /f "tokens=2 delims==" %%i in ('findstr "^PORT=" .env') do set PORT=%%i
if "%PORT%"=="" set PORT=8000

:: Build and start
echo 🐳 Building Docker image...
docker-compose build

echo 🚀 Starting Medical Image Rater...
docker-compose up -d

:: Wait for service to be ready
echo ⏳ Waiting for service to start...
timeout /t 10 /nobreak >nul

:: Check if service is running
curl -f http://localhost:%PORT% >nul 2>&1
if %errorlevel%==0 (
    echo.
    echo 🎉 SUCCESS! Medical Image Rater is running!
    echo.
    echo 🌐 Access the application:
    echo    Web Interface: http://localhost:%PORT%
    echo    Admin Panel:   http://localhost:%PORT%/admin/
    echo.
    echo 🔐 Default admin credentials:
    echo    Username: admin
    echo    Password: admin123
    echo.
    echo 📊 To view logs:
    echo    docker-compose logs -f
    echo.
    echo 🛑 To stop:
    echo    docker-compose down
    echo.
) else (
    echo ❌ ERROR: Service failed to start properly
    echo 📊 Check logs: docker-compose logs
)

pause