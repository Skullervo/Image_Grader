#!/usr/bin/env python3
"""
Enhanced CT Volume Analysis Script for HU Conversion
Analyzes entire CT volumes (all slices) to understand pixel value distribution
"""

import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import pydicom
import json
from collections import defaultdict

# Add Django settings
sys.path.append(str(Path(__file__).parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'mri_rater.settings')

import django
django.setup()

from mri_rater.settings import AEC_RATER_DB_ROOT


def load_dicom_volume(dicom_files, max_slices=None):
    """Load multiple DICOM files as a 3D volume"""
    volume_data = []
    metadata_list = []
    
    # Sort files by filename (assuming numbered sequence)
    sorted_files = sorted(dicom_files, key=lambda x: x.name)
    
    if max_slices:
        sorted_files = sorted_files[:max_slices]
    
    print(f"Loading {len(sorted_files)} DICOM slices...")
    
    for i, file_path in enumerate(sorted_files):
        try:
            ds = pydicom.dcmread(file_path)
            pixel_data = ds.pixel_array
            
            # Store first slice metadata
            if i == 0:
                metadata = extract_dicom_metadata(ds)
                metadata_list.append(metadata)
            
            volume_data.append(pixel_data)
            
            if (i + 1) % 100 == 0:
                print(f"  Loaded {i + 1} slices...")
                
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            continue
    
    if volume_data:
        # Convert to 3D numpy array
        volume_3d = np.stack(volume_data, axis=0)
        print(f"Created 3D volume with shape: {volume_3d.shape}")
        return volume_3d, metadata_list[0] if metadata_list else {}
    
    return None, {}


def extract_dicom_metadata(ds):
    """Extract relevant DICOM metadata"""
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
    
    return metadata


def analyze_volume_statistics(volume_3d, metadata):
    """Analyze 3D volume statistics"""
    stats = {
        'shape': volume_3d.shape,
        'dtype': str(volume_3d.dtype),
        'total_voxels': int(volume_3d.size),
        'min_value': int(volume_3d.min()),
        'max_value': int(volume_3d.max()),
        'mean_value': float(volume_3d.mean()),
        'std_value': float(volume_3d.std()),
        'metadata': metadata
    }
    
    # Calculate percentiles for better understanding of distribution
    percentiles = np.percentile(volume_3d, [1, 5, 10, 25, 50, 75, 90, 95, 99])
    stats['percentiles'] = {
        '1%': float(percentiles[0]),
        '5%': float(percentiles[1]),
        '10%': float(percentiles[2]),
        '25%': float(percentiles[3]),
        '50%': float(percentiles[4]),
        '75%': float(percentiles[5]),
        '90%': float(percentiles[6]),
        '95%': float(percentiles[7]),
        '99%': float(percentiles[8]),
    }
    
    # Calculate HU values if possible
    if 'rescale_slope' in metadata and 'rescale_intercept' in metadata:
        hu_volume = volume_3d * metadata['rescale_slope'] + metadata['rescale_intercept']
        stats['hu_min'] = float(hu_volume.min())
        stats['hu_max'] = float(hu_volume.max())
        stats['hu_mean'] = float(hu_volume.mean())
        stats['hu_std'] = float(hu_volume.std())
        
        # HU percentiles
        hu_percentiles = np.percentile(hu_volume, [1, 5, 10, 25, 50, 75, 90, 95, 99])
        stats['hu_percentiles'] = {
            '1%': float(hu_percentiles[0]),
            '5%': float(hu_percentiles[1]),
            '10%': float(hu_percentiles[2]),
            '25%': float(hu_percentiles[3]),
            '50%': float(hu_percentiles[4]),
            '75%': float(hu_percentiles[5]),
            '90%': float(hu_percentiles[6]),
            '95%': float(hu_percentiles[7]),
            '99%': float(hu_percentiles[8]),
        }
    
    # Analyze slice-by-slice variation
    slice_stats = []
    for i in range(min(10, volume_3d.shape[0])):  # First 10 slices
        slice_data = volume_3d[i]
        slice_stat = {
            'slice_index': i,
            'min': int(slice_data.min()),
            'max': int(slice_data.max()),
            'mean': float(slice_data.mean()),
            'std': float(slice_data.std()),
            'unique_values': len(np.unique(slice_data))
        }
        slice_stats.append(slice_stat)
    
    stats['slice_analysis'] = slice_stats
    
    # Check for constant values (possible issue)
    unique_values = np.unique(volume_3d)
    stats['unique_values_count'] = len(unique_values)
    stats['is_constant'] = len(unique_values) == 1
    
    if len(unique_values) <= 10:
        stats['unique_values'] = [int(v) for v in unique_values]
    
    return stats


def suggest_hu_conversion(stats):
    """Suggest HU conversion parameters based on data"""
    suggestions = []
    
    if stats['is_constant']:
        suggestions.append("⚠️ WARNING: All pixels have the same value - this may indicate a data issue")
        return suggestions
    
    # CBCT typical values
    if stats['metadata'].get('modality') == 'CBCT':
        suggestions.append("📊 CBCT Data detected")
        
        # Typical CBCT range
        min_val = stats['min_value']
        max_val = stats['max_value']
        
        # Suggest conversion to approximate HU scale
        # CBCT typically ranges from air (-1000 HU) to bone (+3000 HU)
        # Common approach: normalize to 12-bit range then convert
        
        if min_val >= 0:  # Unsigned data
            # Assume air is around minimum value, bone around maximum
            suggested_intercept = -1000 - min_val
            suggested_slope = 4000 / (max_val - min_val) if max_val != min_val else 1
            
            suggestions.append(f"💡 Suggested HU conversion for unsigned CBCT:")
            suggestions.append(f"   Slope: {suggested_slope:.3f}")
            suggestions.append(f"   Intercept: {suggested_intercept:.1f}")
            suggestions.append(f"   Formula: HU = pixel_value * {suggested_slope:.3f} + {suggested_intercept:.1f}")
        else:  # Signed data
            suggestions.append("📋 Signed data detected - may already be in HU or similar scale")
    
    # Check data range
    data_range = stats['max_value'] - stats['min_value']
    if data_range > 4000:
        suggestions.append("📈 Large dynamic range detected - good for detailed imaging")
    elif data_range < 100:
        suggestions.append("⚠️ Small dynamic range - may need contrast adjustment")
    
    return suggestions


def main():
    """Main analysis function"""
    print("Enhanced CT Volume Analysis Script")
    print("=" * 60)
    
    # Check if AEC_RATER_DB_ROOT exists
    if not AEC_RATER_DB_ROOT.exists():
        print(f"Error: AEC_RATER_DB_ROOT directory does not exist: {AEC_RATER_DB_ROOT}")
        return
    
    print(f"Scanning directory: {AEC_RATER_DB_ROOT}")
    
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
    
    # Group files by directory (assuming each directory is a study/series)
    studies = defaultdict(list)
    for file_path in dicom_files:
        study_dir = file_path.parent
        studies[study_dir].append(file_path)
    
    print(f"Found {len(studies)} studies/series")
    
    # Analyze first study with reasonable number of slices
    for study_dir, study_files in studies.items():
        print(f"\nAnalyzing study: {study_dir.name}")
        print(f"Number of files: {len(study_files)}")
        
        # Load first 200 slices max for analysis (to avoid memory issues)
        max_slices = min(200, len(study_files))
        
        volume_3d, metadata = load_dicom_volume(study_files, max_slices=max_slices)
        
        if volume_3d is not None:
            print(f"\n📊 Analyzing 3D volume...")
            stats = analyze_volume_statistics(volume_3d, metadata)
            
            # Print results
            print(f"\n" + "="*50)
            print("VOLUME ANALYSIS RESULTS")
            print("="*50)
            print(f"Volume shape: {stats['shape']} (slices, height, width)")
            print(f"Data type: {stats['dtype']}")
            print(f"Total voxels: {stats['total_voxels']:,}")
            print(f"Pixel value range: {stats['min_value']} - {stats['max_value']}")
            print(f"Mean: {stats['mean_value']:.2f}, Std: {stats['std_value']:.2f}")
            print(f"Unique values: {stats['unique_values_count']}")
            
            if stats['is_constant']:
                print("⚠️ WARNING: All pixels have identical values!")
            
            print(f"\nPixel Value Percentiles:")
            for percentile, value in stats['percentiles'].items():
                print(f"  {percentile}: {value:.1f}")
            
            # HU analysis
            if 'hu_min' in stats:
                print(f"\nHU Values (from DICOM tags):")
                print(f"HU range: {stats['hu_min']:.1f} - {stats['hu_max']:.1f}")
                print(f"HU percentiles:")
                for percentile, value in stats['hu_percentiles'].items():
                    print(f"  {percentile}: {value:.1f}")
            
            # Slice analysis
            print(f"\nSlice-by-slice analysis (first 10 slices):")
            for slice_stat in stats['slice_analysis']:
                print(f"  Slice {slice_stat['slice_index']}: "
                      f"range {slice_stat['min']}-{slice_stat['max']}, "
                      f"mean {slice_stat['mean']:.1f}, "
                      f"unique values: {slice_stat['unique_values']}")
            
            # Metadata
            print(f"\nDICOM Metadata:")
            for key, value in metadata.items():
                print(f"  {key}: {value}")
            
            # Suggestions
            suggestions = suggest_hu_conversion(stats)
            print(f"\n🔧 RECOMMENDATIONS:")
            for suggestion in suggestions:
                print(f"  {suggestion}")
            
            # Save results
            output_file = Path(__file__).parent / 'ct_volume_analysis.json'
            with open(output_file, 'w') as f:
                json.dump(stats, f, indent=2)
            
            print(f"\n📁 Detailed analysis saved to: {output_file}")
            
            # Generate histogram if reasonable data range
            if not stats['is_constant'] and stats['unique_values_count'] > 10:
                try:
                    plt.figure(figsize=(12, 8))
                    
                    # Sample data for histogram (to avoid memory issues)
                    sample_data = volume_3d.flatten()[::100]  # Every 100th pixel
                    
                    plt.subplot(2, 1, 1)
                    plt.hist(sample_data, bins=100, alpha=0.7, edgecolor='black')
                    plt.title('Pixel Value Distribution (Sample)')
                    plt.xlabel('Pixel Value')
                    plt.ylabel('Frequency')
                    plt.grid(True, alpha=0.3)
                    
                    # If HU conversion available, show HU histogram too
                    if 'hu_min' in stats:
                        plt.subplot(2, 1, 2)
                        hu_sample = sample_data * metadata['rescale_slope'] + metadata['rescale_intercept']
                        plt.hist(hu_sample, bins=100, alpha=0.7, edgecolor='black', color='orange')
                        plt.title('HU Value Distribution (Sample)')
                        plt.xlabel('HU Value')
                        plt.ylabel('Frequency')
                        plt.grid(True, alpha=0.3)
                    
                    plt.tight_layout()
                    plot_file = Path(__file__).parent / 'ct_histogram.png'
                    plt.savefig(plot_file, dpi=150, bbox_inches='tight')
                    print(f"📊 Histogram saved to: {plot_file}")
                    plt.close()
                    
                except Exception as e:
                    print(f"Could not generate histogram: {e}")
            
            break  # Analyze only first study for now
        
        else:
            print("Failed to load volume data")
            continue


if __name__ == "__main__":
    main()