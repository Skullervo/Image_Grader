#!/usr/bin/env python3
"""
CT Image Analysis Script for HU Conversion
Analyzes CT images to understand pixel value distribution and HU conversion
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import pydicom
from PIL import Image
import json

# Add Django settings
sys.path.append(str(Path(__file__).parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mri_rater.settings')

import django
django.setup()

from mri_rater.settings import AEC_RATER_DB_ROOT


def analyze_dicom_file(dicom_path):
    """Analyze a single DICOM file for pixel values and metadata"""
    try:
        ds = pydicom.dcmread(dicom_path)
        
        # Get pixel data
        pixel_data = ds.pixel_array
        
        # Basic statistics
        stats = {
            'file_path': str(dicom_path),
            'shape': pixel_data.shape,
            'dtype': str(pixel_data.dtype),
            'min_value': int(pixel_data.min()),
            'max_value': int(pixel_data.max()),
            'mean_value': float(pixel_data.mean()),
            'std_value': float(pixel_data.std()),
        }
        
        # DICOM metadata relevant to HU conversion
        metadata = {}
        
        # Check for rescale slope and intercept (for HU conversion)
        if hasattr(ds, 'RescaleSlope'):
            metadata['rescale_slope'] = float(ds.RescaleSlope)
        
        if hasattr(ds, 'RescaleIntercept'):
            metadata['rescale_intercept'] = float(ds.RescaleIntercept)
            
        if hasattr(ds, 'RescaleType'):
            metadata['rescale_type'] = str(ds.RescaleType)
            
        # Window/Level settings
        if hasattr(ds, 'WindowCenter'):
            metadata['window_center'] = ds.WindowCenter
            
        if hasattr(ds, 'WindowWidth'):
            metadata['window_width'] = ds.WindowWidth
            
        # Other useful metadata
        if hasattr(ds, 'Modality'):
            metadata['modality'] = str(ds.Modality)
            
        if hasattr(ds, 'PhotometricInterpretation'):
            metadata['photometric_interpretation'] = str(ds.PhotometricInterpretation)
            
        if hasattr(ds, 'BitsStored'):
            metadata['bits_stored'] = int(ds.BitsStored)
            
        if hasattr(ds, 'BitsAllocated'):
            metadata['bits_allocated'] = int(ds.BitsAllocated)
            
        if hasattr(ds, 'PixelRepresentation'):
            metadata['pixel_representation'] = int(ds.PixelRepresentation)
        
        stats['metadata'] = metadata
        
        # Calculate HU values if possible
        if 'rescale_slope' in metadata and 'rescale_intercept' in metadata:
            hu_values = pixel_data * metadata['rescale_slope'] + metadata['rescale_intercept']
            stats['hu_min'] = float(hu_values.min())
            stats['hu_max'] = float(hu_values.max())
            stats['hu_mean'] = float(hu_values.mean())
            stats['hu_std'] = float(hu_values.std())
            
            # HU value distribution
            hu_percentiles = np.percentile(hu_values, [1, 5, 25, 50, 75, 95, 99])
            stats['hu_percentiles'] = {
                '1%': float(hu_percentiles[0]),
                '5%': float(hu_percentiles[1]),
                '25%': float(hu_percentiles[2]),
                '50%': float(hu_percentiles[3]),
                '75%': float(hu_percentiles[4]),
                '95%': float(hu_percentiles[5]),
                '99%': float(hu_percentiles[6]),
            }
        
        return stats, pixel_data
        
    except Exception as e:
        print(f"Error analyzing {dicom_path}: {e}")
        return None, None


def analyze_image_file(image_path):
    """Analyze a regular image file (PNG, JPG, etc.)"""
    try:
        img = Image.open(image_path)
        pixel_data = np.array(img)
        
        # Convert to grayscale if needed
        if len(pixel_data.shape) == 3:
            pixel_data = np.mean(pixel_data, axis=2)
        
        stats = {
            'file_path': str(image_path),
            'shape': pixel_data.shape,
            'dtype': str(pixel_data.dtype),
            'min_value': int(pixel_data.min()),
            'max_value': int(pixel_data.max()),
            'mean_value': float(pixel_data.mean()),
            'std_value': float(pixel_data.std()),
        }
        
        return stats, pixel_data
        
    except Exception as e:
        print(f"Error analyzing {image_path}: {e}")
        return None, None


def scan_directory_for_images(directory_path):
    """Scan directory for DICOM and image files"""
    image_files = []
    
    # Common image extensions
    image_extensions = {'.dcm', '.dicom', '.png', '.jpg', '.jpeg', '.tiff', '.tif', '.bmp'}
    
    for root, dirs, files in os.walk(directory_path):
        for file in files:
            file_path = Path(root) / file
            if file_path.suffix.lower() in image_extensions or file.lower().endswith('.dcm'):
                image_files.append(file_path)
    
    return image_files


def main():
    """Main analysis function"""
    print("CT Image Analysis Script")
    print("=" * 50)
    
    # Check if AEC_RATER_DB_ROOT exists
    if not AEC_RATER_DB_ROOT.exists():
        print(f"Error: AEC_RATER_DB_ROOT directory does not exist: {AEC_RATER_DB_ROOT}")
        print("Please check the path in settings.py")
        return
    
    print(f"Scanning directory: {AEC_RATER_DB_ROOT}")
    
    # Find all image files
    image_files = scan_directory_for_images(AEC_RATER_DB_ROOT)
    
    if not image_files:
        print("No image files found!")
        return
    
    print(f"Found {len(image_files)} image files")
    
    # Analyze first few files to understand the data
    analysis_results = []
    max_files_to_analyze = min(5, len(image_files))
    
    print(f"\nAnalyzing first {max_files_to_analyze} files:")
    print("-" * 40)
    
    for i, file_path in enumerate(image_files[:max_files_to_analyze]):
        print(f"\nFile {i+1}: {file_path.name}")
        
        # Try DICOM first, then regular image
        if file_path.suffix.lower() in {'.dcm', '.dicom'} or 'dcm' in file_path.name.lower():
            stats, pixel_data = analyze_dicom_file(file_path)
        else:
            stats, pixel_data = analyze_image_file(file_path)
        
        if stats:
            analysis_results.append(stats)
            
            # Print basic info
            print(f"  Shape: {stats['shape']}")
            print(f"  Data type: {stats['dtype']}")
            print(f"  Pixel values: {stats['min_value']} - {stats['max_value']}")
            print(f"  Mean: {stats['mean_value']:.2f}, Std: {stats['std_value']:.2f}")
            
            # Print HU info if available
            if 'hu_min' in stats:
                print(f"  HU values: {stats['hu_min']:.1f} - {stats['hu_max']:.1f}")
                print(f"  HU Mean: {stats['hu_mean']:.1f}, HU Std: {stats['hu_std']:.1f}")
                
            # Print metadata if available
            if 'metadata' in stats and stats['metadata']:
                print("  DICOM metadata:")
                for key, value in stats['metadata'].items():
                    print(f"    {key}: {value}")
    
    # Save results
    output_file = Path(__file__).parent / 'ct_analysis_results.json'
    with open(output_file, 'w') as f:
        json.dump(analysis_results, f, indent=2)
    
    print(f"\nAnalysis results saved to: {output_file}")
    
    # Summary
    print("\n" + "="*50)
    print("SUMMARY")
    print("="*50)
    
    if analysis_results:
        # Pixel value ranges
        all_mins = [r['min_value'] for r in analysis_results]
        all_maxs = [r['max_value'] for r in analysis_results]
        
        print(f"Overall pixel value range: {min(all_mins)} - {max(all_maxs)}")
        
        # Check for HU conversion parameters
        has_hu_conversion = any('hu_min' in r for r in analysis_results)
        
        if has_hu_conversion:
            print("✓ HU conversion parameters found in DICOM files")
            hu_files = [r for r in analysis_results if 'hu_min' in r]
            hu_mins = [r['hu_min'] for r in hu_files]
            hu_maxs = [r['hu_max'] for r in hu_files]
            print(f"HU value range: {min(hu_mins):.1f} - {max(hu_maxs):.1f}")
        else:
            print("⚠ No HU conversion parameters found")
            print("Raw pixel values will need manual HU conversion")
            
        # Recommendations
        print("\nRECOMMENDations:")
        print("1. For CT images, typical HU ranges:")
        print("   - Air: -1000 HU")
        print("   - Bone: +1000 to +3000 HU")
        print("   - Soft tissue: 0 to +100 HU")
        print("   - Water: 0 HU")
        
        if not has_hu_conversion:
            print("2. Since no HU conversion found, you may need to:")
            print("   - Apply manual conversion: HU = pixel_value * slope + intercept")
            print("   - Use typical CT values: slope=1, intercept=-1024")
    
    print(f"\nNext steps:")
    print(f"1. Review {output_file} for detailed analysis")
    print(f"2. Implement HU conversion in viewer.js")
    print(f"3. Set appropriate window/level presets")


if __name__ == "__main__":
    main()