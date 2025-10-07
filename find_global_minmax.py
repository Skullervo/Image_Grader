#!/usr/bin/env python3
"""
Simple CT Global Min/Max Analysis
Finds the absolute minimum and maximum pixel values across all DICOM files
"""

import os
import sys
import numpy as np
from pathlib import Path
import pydicom
import time

# Add Django settings
sys.path.append(str(Path(__file__).parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mri_rater.settings')

import django
django.setup()

from mri_rater.settings import AEC_RATER_DB_ROOT


def find_global_min_max():
    """Find global min and max across all DICOM files"""
    print("Global CT Intensity Analysis")
    print("=" * 40)
    
    # Check if directory exists
    if not AEC_RATER_DB_ROOT.exists():
        print(f"Error: Directory does not exist: {AEC_RATER_DB_ROOT}")
        return
    
    print(f"Scanning: {AEC_RATER_DB_ROOT}")
    
    # Find all DICOM files
    dicom_files = []
    for root, dirs, files in os.walk(AEC_RATER_DB_ROOT):
        for file in files:
            file_path = Path(root) / file
            if file_path.suffix.lower() in {'.dcm', '.dicom'} or 'dcm' in file.lower():
                dicom_files.append(file_path)
    
    if not dicom_files:
        print("No DICOM files found!")
        return
    
    print(f"Found {len(dicom_files)} DICOM files")
    print("Processing all files to find global min/max...")
    
    # Initialize min/max values
    global_min = float('inf')
    global_max = float('-inf')
    
    processed_files = 0
    start_time = time.time()
    
    for i, file_path in enumerate(dicom_files):
        try:
            # Read DICOM file
            ds = pydicom.dcmread(file_path)
            pixel_data = ds.pixel_array
            
            # Get min and max for this slice
            slice_min = pixel_data.min()
            slice_max = pixel_data.max()
            
            # Update global min/max
            if slice_min < global_min:
                global_min = slice_min
            
            if slice_max > global_max:
                global_max = slice_max
            
            processed_files += 1
            
            # Progress update every 500 files
            if (i + 1) % 500 == 0:
                elapsed = time.time() - start_time
                remaining = len(dicom_files) - (i + 1)
                rate = (i + 1) / elapsed
                eta = remaining / rate if rate > 0 else 0
                
                print(f"  Processed {i + 1}/{len(dicom_files)} files "
                      f"({(i+1)/len(dicom_files)*100:.1f}%) "
                      f"- Current range: {global_min} to {global_max} "
                      f"- ETA: {eta/60:.1f} min")
        
        except Exception as e:
            print(f"  Error reading {file_path.name}: {e}")
            continue
    
    elapsed_total = time.time() - start_time
    
    # Results
    print("\n" + "=" * 60)
    print("GLOBAL INTENSITY ANALYSIS RESULTS")
    print("=" * 60)
    print(f"Total files processed: {processed_files}/{len(dicom_files)}")
    print(f"Processing time: {elapsed_total/60:.2f} minutes")
    print(f"")
    print(f"🎯 GLOBAL MINIMUM INTENSITY: {global_min}")
    print(f"🎯 GLOBAL MAXIMUM INTENSITY: {global_max}")
    print(f"📊 INTENSITY RANGE: {global_max - global_min}")
    print(f"📈 DATA TYPE: int16 (typical for DICOM)")
    
    # Save simple results
    results = {
        'total_files': len(dicom_files),
        'processed_files': processed_files,
        'global_min': int(global_min),
        'global_max': int(global_max),
        'intensity_range': int(global_max - global_min),
        'processing_time_minutes': elapsed_total/60
    }
    
    import json
    output_file = Path(__file__).parent / 'global_intensity_results.json'
    with open(output_file, 'w') as f:
        json.dump(results, f, indent=2)
    
    print(f"\n📁 Results saved to: {output_file}")
    
    # HU conversion suggestions
    print(f"\n💡 HU CONVERSION SUGGESTIONS:")
    print(f"Since these are CBCT images without HU tags, typical approaches:")
    print(f"")
    print(f"Option 1 - Linear mapping to standard HU range:")
    print(f"  # Map current range to -1000 (air) to +3000 (bone)")
    print(f"  slope = 4000 / {global_max - global_min}")
    print(f"  intercept = -1000 - ({global_min} * slope)")
    slope = 4000 / (global_max - global_min) if global_max != global_min else 1
    intercept = -1000 - (global_min * slope)
    print(f"  Calculated: slope = {slope:.6f}, intercept = {intercept:.1f}")
    print(f"")
    print(f"Option 2 - Center around water (0 HU):")
    mid_value = (global_min + global_max) / 2
    print(f"  # Center middle value ({mid_value:.0f}) at 0 HU")
    print(f"  intercept = -{mid_value:.0f}")
    print(f"  slope = 1 (or adjust based on desired range)")
    print(f"")
    print(f"🔧 Next step: Implement HU conversion in viewer.js with these values")
    
    return global_min, global_max


if __name__ == "__main__":
    find_global_min_max()