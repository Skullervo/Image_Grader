import pydicom
from pathlib import Path

# Check rescale parameters from a sample DICOM
aec_path = Path(r'C:\Users\sylisiur\OneDrive - University of Oulu and Oamk\Desktop\AEC Rater DB\AEC Rater DB\VA\H\J\1')
dcm_file = aec_path / 'IM_300.dcm'

if dcm_file.exists():
    ds = pydicom.dcmread(dcm_file)
    print(f'File: {dcm_file.name}')
    print(f'Rescale Slope: {getattr(ds, "RescaleSlope", "Not found")}')
    print(f'Rescale Intercept: {getattr(ds, "RescaleIntercept", "Not found")}')
    print(f'Pixel range: {ds.pixel_array.min()} - {ds.pixel_array.max()}')
    
    # Calculate HU range if rescale parameters exist
    if hasattr(ds, 'RescaleSlope') and hasattr(ds, 'RescaleIntercept'):
        slope = float(ds.RescaleSlope)
        intercept = float(ds.RescaleIntercept)
        
        min_hu = (ds.pixel_array.min() * slope) + intercept
        max_hu = (ds.pixel_array.max() * slope) + intercept
        print(f'HU range: {min_hu:.1f} - {max_hu:.1f}')
        
        # Show some typical window settings in HU
        print('\nTypical CT window settings in HU:')
        print('- Lung: Center=-600, Width=1600')
        print('- Abdomen: Center=50, Width=350') 
        print('- Bone: Center=300, Width=1500')
        print('- Brain: Center=40, Width=80')
    else:
        print('No rescale parameters - cannot convert to HU')
else:
    print(f'File not found: {dcm_file}')