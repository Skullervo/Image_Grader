# Sample Data Structure

This directory shows the expected structure for your DICOM data.

## Required Structure:
```
VA/
├── H/              # Main category H
│   ├── J/          # Sub category J
│   │   ├── 1/      # Dataset 1 (DICOM files)
│   │   └── 2/      # Dataset 2 (DICOM files)
│   ├── R/          # Sub category R
│   │   ├── 1/
│   │   └── 2/
│   └── T/          # Sub category T
│       ├── 1/
│       └── 2/
└── K/              # Main category K
    ├── J/
    │   ├── 1/
    │   └── 2/
    └── R/
        ├── 1/
        └── 2/
```

## How to use:
1. Replace this sample_data folder with your actual DICOM data
2. Make sure the folder structure matches the pattern above
3. Each numbered folder (1, 2) should contain DICOM files (.dcm)

## For Docker:
Mount your data directory when running:
```bash
docker run -v /path/to/your/data:/app/data medical-image-rater
```