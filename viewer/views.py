from django.shortcuts import render, get_object_or_404
from django.http import JsonResponse, HttpResponse
from django.conf import settings
from .models import AnatomySession, ImagePair
import os
import json
from pathlib import Path
from PIL import Image
import pydicom
import numpy as np
import io
import base64


def index(request):
    """Main viewer page"""
    # Check if AEC Rater DB exists
    aec_db_exists = settings.AEC_RATER_DB_ROOT.exists()
    
    context = {
        'aec_db_exists': aec_db_exists,
        'aec_db_path': str(settings.AEC_RATER_DB_ROOT)
    }
    return render(request, 'viewer/index.html', context)


def get_random_anatomy(request):
    """Get a random anatomy session"""
    try:
        session = AnatomySession.create_random_session()
        if session:
            image_pairs = session.get_image_pairs()
            return JsonResponse({
                'success': True,
                'session_id': session.id,
                'anatomy_name': f"{session.main_category}/{session.sub_category}",
                'image_pairs': image_pairs,
                'total_slices': len(image_pairs)
            })
        else:
            return JsonResponse({
                'success': False,
                'error': 'Ei löytynyt sopivia anatomian alueita'
            })
            
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Virhe satunnaistamisessa: {str(e)}'
        })


def get_anatomy_images(request, session_id):
    """Get list of images for an anatomy session"""
    try:
        session = get_object_or_404(AnatomySession, id=session_id)
        image_pairs = session.get_image_pairs()
        
        return JsonResponse({
            'success': True,
            'anatomy_name': f"{session.main_category}/{session.sub_category}",
            'image_pairs': image_pairs,
            'total_slices': len(image_pairs)
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        })


def get_image(request, session_id, folder_num, filename):
    """Serve individual images with optional windowing"""
    try:
        session = get_object_or_404(AnatomySession, id=session_id)
        anatomy_path = Path(session.anatomy_path)
        folder_path = anatomy_path / str(folder_num)
        image_path = folder_path / filename
        
        if not image_path.exists():
            return HttpResponse('Image not found', status=404)
        
        # Get windowing parameters from request
        window_center = request.GET.get('wc')
        window_width = request.GET.get('ww')
        
        # Load and process DICOM image
        if filename.lower().endswith('.dcm'):
            ds = pydicom.dcmread(image_path)
            pixel_array = ds.pixel_array.astype(np.float32)
            
            # Get DICOM default windowing if available
            dicom_wc = getattr(ds, 'WindowCenter', None)
            dicom_ww = getattr(ds, 'WindowWidth', None)
            
            # Convert to float if they exist
            if dicom_wc is not None:
                dicom_wc = float(dicom_wc[0]) if isinstance(dicom_wc, (list, tuple)) else float(dicom_wc)
            if dicom_ww is not None:
                dicom_ww = float(dicom_ww[0]) if isinstance(dicom_ww, (list, tuple)) else float(dicom_ww)
            
            # Apply windowing
            if window_center is not None and window_width is not None:
                # User-specified windowing
                wc = float(window_center)
                ww = float(window_width)
                
                min_val = wc - ww / 2
                max_val = wc + ww / 2
                
                # Apply windowing
                pixel_array = np.clip(pixel_array, min_val, max_val)
                pixel_array = ((pixel_array - min_val) / (max_val - min_val) * 255).astype(np.uint8)
                
            elif dicom_wc is not None and dicom_ww is not None:
                # Use DICOM windowing
                min_val = dicom_wc - dicom_ww / 2
                max_val = dicom_wc + dicom_ww / 2
                
                pixel_array = np.clip(pixel_array, min_val, max_val)
                pixel_array = ((pixel_array - min_val) / (max_val - min_val) * 255).astype(np.uint8)
                
            else:
                # Auto-scale based on image statistics
                # Use 1st and 99th percentile to avoid outliers
                p1 = np.percentile(pixel_array, 1)
                p99 = np.percentile(pixel_array, 99)
                
                pixel_array = np.clip(pixel_array, p1, p99)
                pixel_array = ((pixel_array - p1) / (p99 - p1) * 255).astype(np.uint8)
            
            # Convert to PIL Image
            image = Image.fromarray(pixel_array, mode='L')
        else:
            # Regular image file
            image = Image.open(image_path)
            if image.mode != 'RGB':
                image = image.convert('RGB')
        
        # Convert to bytes
        img_io = io.BytesIO()
        image.save(img_io, format='PNG')
        img_io.seek(0)
        
        response = HttpResponse(img_io.getvalue(), content_type='image/png')
        response['Cache-Control'] = 'max-age=3600'
        return response
        
    except Exception as e:
        return HttpResponse(f'Error: {str(e)}', status=500)


def get_image_stats(request, session_id, folder_num, filename):
    """Get DICOM image statistics for windowing"""
    try:
        session = get_object_or_404(AnatomySession, id=session_id)
        anatomy_path = Path(session.anatomy_path)
        folder_path = anatomy_path / str(folder_num)
        image_path = folder_path / filename
        
        if not image_path.exists():
            return JsonResponse({'error': 'Image not found'}, status=404)
        
        if filename.lower().endswith('.dcm'):
            ds = pydicom.dcmread(image_path)
            pixel_array = ds.pixel_array.astype(np.float32)
            
            # Get DICOM windowing if available
            dicom_wc = getattr(ds, 'WindowCenter', None)
            dicom_ww = getattr(ds, 'WindowWidth', None)
            
            # Convert to float if they exist
            if dicom_wc is not None:
                dicom_wc = float(dicom_wc[0]) if isinstance(dicom_wc, (list, tuple)) else float(dicom_wc)
            if dicom_ww is not None:
                dicom_ww = float(dicom_ww[0]) if isinstance(dicom_ww, (list, tuple)) else float(dicom_ww)
            
            # Calculate image statistics
            stats = {
                'min': float(pixel_array.min()),
                'max': float(pixel_array.max()),
                'mean': float(pixel_array.mean()),
                'std': float(pixel_array.std()),
                'p1': float(np.percentile(pixel_array, 1)),
                'p99': float(np.percentile(pixel_array, 99)),
                'dicom_window_center': dicom_wc,
                'dicom_window_width': dicom_ww,
                'recommended_center': float(pixel_array.mean()),
                'recommended_width': float(max(pixel_array.std() * 4, 1000))  # Minimum width of 1000
            }
            
            return JsonResponse(stats)
        else:
            return JsonResponse({'error': 'Not a DICOM file'}, status=400)
            
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def get_pixel_value(request, session_id, folder_num, filename):
    """Get pixel value at specific coordinates"""
    try:
        # Get coordinates from query parameters
        x = int(request.GET.get('x', 0))
        y = int(request.GET.get('y', 0))
        
        # Get the session
        session = AnatomySession.objects.get(id=session_id)
        
        # Construct full path using anatomy_path
        full_path = os.path.join(
            session.anatomy_path,
            str(folder_num),
            filename
        )
        
        if not os.path.exists(full_path):
            return JsonResponse({'error': 'File not found'}, status=404)
        
        # Read DICOM file
        if filename.lower().endswith('.dcm'):
            dicom_data = pydicom.dcmread(full_path)
            pixel_array = dicom_data.pixel_array
            
            # Check if coordinates are valid
            if 0 <= x < pixel_array.shape[1] and 0 <= y < pixel_array.shape[0]:
                pixel_value = int(pixel_array[y, x])  # Note: numpy uses [row, col] indexing
                
                return JsonResponse({
                    'pixel_value': pixel_value,
                    'x': x,
                    'y': y,
                    'image_width': pixel_array.shape[1],
                    'image_height': pixel_array.shape[0]
                })
            else:
                return JsonResponse({'error': 'Coordinates out of bounds'}, status=400)
        else:
            return JsonResponse({'error': 'Not a DICOM file'}, status=400)
            
    except ValueError:
        return JsonResponse({'error': 'Invalid coordinates'}, status=400)
    except AnatomySession.DoesNotExist:
        return JsonResponse({'error': 'Session not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
