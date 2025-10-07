# Medical Image Comparison Application

Django-based web application for comparing medical images (MRI, CT, X-ray, etc.) side by side. The application enables simultaneous viewing of two image series with windowing and browsing features, plus comprehensive comparison functionality.

## Features

- **Side-by-side image display**: Two image windows for comparison
- **Image browsing**: Easy navigation through image series
- **Windowing/Level**: Adjustable window center and window width settings
- **DICOM support**: Support for both DICOM and regular image files
- **Medical interface**: Dark background for optimal image viewing
- **Responsive UI**: Works on different screen sizes
- **Keyboard shortcuts**: Quick navigation with keyboard
- **Comparison system**: Systematic image quality comparison with database storage
- **Statistics**: Comprehensive comparison statistics and results tracking
- **Random anatomy selection**: Automated anatomy randomization for unbiased comparisons

## Installation Guide

### 1. Dependencies

The project uses a Python virtual environment that is already configured. Required packages:
- Django
- Pillow (image processing)
- pydicom (DICOM files)
- numpy (numerical computing)
- psycopg2 (PostgreSQL database)

### 2. Database initialization

```powershell
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py makemigrations
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py migrate
```

### 3. Development server startup

```powershell
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py runserver
```

Application is available at: http://127.0.0.1:8000/

## Version Control

The project uses Git version control. Repository is initialized and first commit is done.

### Git Commands

```bash
# Check changes
git status

# Add changes
git add .

# Save changes
git commit -m "Describe changes"

# Show history
git log --oneline
```

### Notes on version control

- **DICOM files are not stored** in version control due to size and privacy
- **Database (db.sqlite3)** is not included in version control
- **Virtual environment (.venv/)** is excluded
- **__pycache__/ folders** are automatically ignored

## Image Directory Structure

Create images in the `mri_images/` directory following this structure:

```
mri_images/
├── brain/          # Anatomical area
│   ├── 1/         # First image series (Dataset 1)
│   │   ├── slice001.dcm
│   │   ├── slice002.dcm
│   │   └── ...
│   └── 2/         # Second image series (Dataset 2)
│       ├── slice001.dcm
│       ├── slice002.dcm
│       └── ...
├── spine/         # Another anatomical area
│   ├── 1/
│   └── 2/
└── ...
```

### Supported file formats

- **DICOM**: `.dcm` (MRI, CT, X-ray)
- **Images**: `.png`, `.jpg`, `.jpeg`

## User Guide

### Basic Usage

1. **Anatomy selection**: Click "Randomize Anatomy" to select random anatomy area
2. **Slice browsing**: Use slider or navigation buttons
3. **Windowing**: Adjust window center and window width values
4. **Reset**: Restore windowing settings to original
5. **Comparison**: Click dataset buttons to select the diagnostically better image

### Keyboard Shortcuts

- `←/→`: Previous/Next slice
- `Home/End`: First/Last slice
- `Ctrl+R`: Reset windowing settings

### Windowing (Window/Level)

- **Window Center**: Gray level midpoint
- **Window Width**: Displayed gray level range
- Optimize contrast according to anatomy

### Comparison System

- **Start comparison**: Select "Randomize Anatomy" to begin
- **Make comparisons**: Click "Dataset 1" or "Dataset 2" to select better image
- **Continue**: Click "Next Comparison" for new random anatomy
- **Finish**: Click "Finish Session" to end and save results
- **View results**: Access detailed statistics and export data

## Technical Implementation

### Backend (Django)

- **Models**: `AnatomySession`, `ImagePair`, `ComparisonSession`, `ImageComparison`
- **Views**: Image loading, processing, and comparison API
- **Database**: PostgreSQL with comprehensive comparison tracking
- **API**: RESTful endpoints for images and comparisons

### Frontend

- **Bootstrap 5**: Responsive UI
- **JavaScript**: Dynamic content and navigation
- **CSS**: Custom medical imaging styles

### Image Processing

- **DICOM**: pydicom library
- **Windowing**: Numpy-based calculations
- **Optimization**: Image caching

## Development History

**v1.0.0** (Initial Release)
- Basic Django application with side-by-side image display
- DICOM file support
- Windowing features
- Synchronized pixel value display
- AEC Rater DB directory structure support
- Medical interface
- Automatic and manual windowing
- Tissue-specific presets
- Complete comparison system with database storage
- Random anatomy selection
- Comprehensive statistics and results tracking
- Authentication support for anonymous users
- Data export functionality

## Database Schema

### AnatomySession
- Tracks randomly selected anatomy areas
- Links to image pairs for comparison

### ImagePair
- Represents paired images from two datasets
- Contains metadata and file paths

### ComparisonSession
- Groups related comparisons
- Tracks user and session metadata

### ImageComparison
- Individual comparison decisions
- Links winner selection to specific image pairs

## API Endpoints

- `GET /anatomy/` - Get random anatomy selection
- `GET /images/<anatomy>/` - Get image pairs for anatomy
- `POST /comparison/start/` - Start new comparison session
- `POST /comparison/submit/` - Submit comparison decision
- `POST /comparison/finish/` - Finish comparison session
- `GET /results/` - View comparison statistics
- `GET /export/` - Export comparison data

## Author Information

Developed with Python 3.12.5 + Django 5.2.7 environment in VS Code editor.

## License

Project for development use.

## Development

### Additional Features

- [x] Image zooming and panning
- [x] Measurement tools
- [ ] Annotations
- [ ] Image export
- [x] User management
- [x] Database storage for comparisons
- [x] Comprehensive statistics
- [x] Data export functionality

### Debugging

During development:
```powershell
# Django debug information
C:/Users/sylisiur/Projects/Rater_django/.venv/Scripts/python.exe manage.py shell

# Log files
tail -f logs/django.log
```

## Contact Information

Developer: Medical Image Comparison Application
Version: 1.0.0
Created: October 2025