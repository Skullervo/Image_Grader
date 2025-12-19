# Views for Elo Rating functionality

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
import json
from pathlib import Path
from django.conf import settings
from django.http import HttpResponse

from .models import EloRatingSession, EloComparison, AnatomySession
from .elorating import create_initial_rating


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def get_elo_comparison_pair(request):
    """Get next pair of folders for Elo rating comparison"""
    try:
        data = json.loads(request.body)
        anatomy_type = data.get('anatomy_type', 'H/J')
        
        # Get or create Elo session for user
        session, created = EloRatingSession.objects.get_or_create(
            user=request.user,
            anatomy_type=anatomy_type
        )
        
        # Initialize folder ratings if this is a new session
        if created or not session.folder_ratings:
            _initialize_folder_ratings(session, anatomy_type)
        
        # Debug: Show current folders in session
        print(f"Current Elo session has {len(session.folder_ratings)} folders: {list(session.folder_ratings.keys())}")
        
        # Check if converged
        print(f"Session is_converged status: {session.is_converged}")
        if session.is_converged:
            print("Elo session is converged - returning converged response")
            return JsonResponse({
                'success': False,
                'converged': True,
                'message': 'Elo ratings have converged. Check admin panel for final results.'
            })
        
        # Get next comparison pair
        pair_keys = session.get_next_comparison_pair()
        if not pair_keys:
            return JsonResponse({
                'success': False,
                'message': 'Unable to generate comparison pair'
            })
        
        folder1_key, folder2_key = pair_keys
        
        # Get folder information
        folder1_info = _get_folder_info(anatomy_type, folder1_key)
        folder2_info = _get_folder_info(anatomy_type, folder2_key)
        
        if not folder1_info or not folder2_info:
            return JsonResponse({
                'success': False,
                'message': 'Unable to load folder information'
            })
        
        return JsonResponse({
            'success': True,
            'session': {
                'comparison_count': session.comparison_count,
                'is_converged': session.is_converged
            },
            'pair': {
                'folder_1': {
                    'key': folder1_key,
                    'rating': session.folder_ratings[folder1_key]['mu'],
                    'image_count': folder1_info['image_count']
                },
                'folder_2': {
                    'key': folder2_key,
                    'rating': session.folder_ratings[folder2_key]['mu'],
                    'image_count': folder2_info['image_count']
                }
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        })


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def record_elo_comparison(request):
    """Record result of Elo rating comparison"""
    try:
        data = json.loads(request.body)
        anatomy_type = data.get('anatomy_type', 'H/J')
        folder_1_key = data.get('folder_1_key')
        folder_2_key = data.get('folder_2_key')
        winner_key = data.get('winner_key')
        
        if not all([folder_1_key, folder_2_key, winner_key]):
            return JsonResponse({
                'success': False,
                'message': 'Missing required parameters'
            })
        
        # Get Elo session
        try:
            session = EloRatingSession.objects.get(
                user=request.user,
                anatomy_type=anatomy_type
            )
        except EloRatingSession.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'No active Elo session found'
            })
        
        # Get ratings before update
        rating1_before = session.folder_ratings[folder_1_key]['mu']
        rating2_before = session.folder_ratings[folder_2_key]['mu']
        
        # Update ratings
        winner = "1" if winner_key == folder_1_key else "2"
        updated1, updated2 = session.update_folder_ratings(folder_1_key, folder_2_key, winner)
        
        # Calculate changes
        change1 = updated1['mu'] - rating1_before
        change2 = updated2['mu'] - rating2_before
        
        # Record the comparison
        EloComparison.objects.create(
            session=session,
            folder_1_key=folder_1_key,
            folder_2_key=folder_2_key,
            winner_key=winner_key,
            folder_1_rating_before=rating1_before,
            folder_2_rating_before=rating2_before,
            folder_1_rating_after=updated1['mu'],
            folder_2_rating_after=updated2['mu'],
            folder_1_change=change1,
            folder_2_change=change2
        )
        
        return JsonResponse({
            'success': True,
            'statistics': {
                'comparison_count': session.comparison_count,
                'converged': session.is_converged,
                'rating_changes': {
                    folder_1_key: {
                        'before': rating1_before,
                        'after': updated1['mu'],
                        'change': change1
                    },
                    folder_2_key: {
                        'before': rating2_before,
                        'after': updated2['mu'],
                        'change': change2
                    }
                }
            }
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        })


@login_required
@require_http_methods(["POST"])
@csrf_exempt
def reset_elo_session(request):
    """Reset Elo rating session - start fresh with all folders"""
    print("=== RESET ELO SESSION CALLED ===")
    try:
        data = json.loads(request.body)
        anatomy_type = data.get('anatomy_type', 'H/J')
        print(f"Reset request for anatomy_type: {anatomy_type}")
        
        # Delete existing session
        deleted_count, _ = EloRatingSession.objects.filter(
            user=request.user,
            anatomy_type=anatomy_type
        ).delete()
        print(f"Deleted {deleted_count} existing sessions")
        
        # Create new session
        session, created = EloRatingSession.objects.get_or_create(
            user=request.user,
            anatomy_type=anatomy_type
        )
        print(f"Created new session (created={created})")
        
        # Initialize with ALL folders (using our fixed function)
        _initialize_folder_ratings(session, anatomy_type)
        
        # Reset convergence flag
        session.is_converged = False
        session.save()
        
        print(f"Initialized session with {len(session.folder_ratings)} folders: {list(session.folder_ratings.keys())}")
        print(f"Session is_converged reset to: {session.is_converged}")
        
        return JsonResponse({
            'success': True,
            'message': f'Elo session reset. Found {len(session.folder_ratings)} folders to compare.',
            'folder_count': len(session.folder_ratings)
        })
        
    except Exception as e:
        print(f"ERROR in reset_elo_session: {str(e)}")
        import traceback
        traceback.print_exc()
        return JsonResponse({
            'success': False,
            'message': f'Error resetting session: {str(e)}'
        })


@login_required
def get_elo_leaderboard(request):
    """Get current Elo rating leaderboard"""
    try:
        anatomy_type = request.GET.get('anatomy_type', 'H/J')
        
        try:
            session = EloRatingSession.objects.get(
                user=request.user,
                anatomy_type=anatomy_type
            )
        except EloRatingSession.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': 'No Elo session found'
            })
        
        leaderboard = session.get_leaderboard()
        
        return JsonResponse({
            'success': True,
            'leaderboard': [
                {
                    'folder': key,
                    'rating': int(rating['mu']),
                    'uncertainty': int(rating['phi']),
                    'games': rating['games'],
                    'wins': rating['wins'],
                    'losses': rating['losses']
                }
                for key, rating in leaderboard
            ],
            'converged': session.is_converged,
            'total_comparisons': session.comparison_count
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Error: {str(e)}'
        })


def _initialize_folder_ratings(session, anatomy_type):
    """Initialize ratings for all individual image packs (10 packs total)"""
    try:
        # Use the same logic as in models.py - look for actual image folders
        aec_root = settings.AEC_RATER_DB_ROOT
        va_path = aec_root / 'VA'
        
        if not va_path.exists():
            print(f"VA directory not found at {va_path}")
            return
            
        print(f"Scanning VA directory for all individual image packs...")
        
        # Get all individual image packs (folders 1 and 2 in each category)
        folder_ratings = {}
        
        # Look through all main categories (H, K)
        for main_cat in va_path.iterdir():
            if main_cat.is_dir() and main_cat.name in ['H', 'K']:
                # Look through all sub categories (J, R, T)
                for sub_cat in main_cat.iterdir():
                    if sub_cat.is_dir():
                        # Check folders 1 and 2 in this category
                        for folder_num in ['1', '2']:
                            folder_path = sub_cat / folder_num
                            
                            if folder_path.exists():
                                # Verify folder has images
                                images = list(folder_path.glob('*.dcm')) + list(folder_path.glob('*.png'))
                                
                                if images:
                                    # Pack key uses underscore to avoid URL issues: "H_J_1", "H_J_2", etc.
                                    pack_key = f"{main_cat.name}_{sub_cat.name}_{folder_num}"
                                    folder_ratings[pack_key] = create_initial_rating()
                                    print(f"Found pack {pack_key} with {len(images)} images")
        
        session.folder_ratings = folder_ratings
        session.save()
        
        print(f"Initialized {len(folder_ratings)} image packs for Elo rating: {list(folder_ratings.keys())}")
                
    except Exception as e:
        print(f"Error initializing folder ratings: {e}")
        import traceback
        traceback.print_exc()


def _get_folder_info(anatomy_type, folder_key):
    """Get folder information including image count for pack (e.g., H_J_1 or H/J/1)"""
    try:
        # Parse pack_key: Handle both "H_J_1" (new) and "H/J/1" (old) formats
        aec_root = settings.AEC_RATER_DB_ROOT
        va_path = aec_root / 'VA'
        
        # Try new format first: "H_J_1" -> main="H", sub="J", pack="1"
        if '_' in folder_key and folder_key.count('_') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('_')
            folder_path = va_path / main_cat / sub_cat / pack_num
        # Try old format: "H/J/1" -> main="H", sub="J", pack="1"  
        elif '/' in folder_key and folder_key.count('/') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('/')
            folder_path = va_path / main_cat / sub_cat / pack_num
        else:
            # Fallback: try direct search
            folder_path = aec_root / folder_key
            
            # If not found directly, try under VA subdirectories  
            if not folder_path.exists():
                if va_path.exists():
                    # Look for the folder in VA subdirectories
                    for main_cat in va_path.iterdir():
                        if main_cat.is_dir():
                            for sub_cat in main_cat.iterdir():
                                if sub_cat.is_dir():
                                    potential_path = sub_cat / folder_key
                                    if potential_path.exists():
                                        folder_path = potential_path
                                        break
        
        if not folder_path.exists():
            print(f"Pack folder not found: {folder_key} (tried path: {folder_path})")
            return None
        
        # Count images in folder
        image_files = list(folder_path.glob('*.dcm')) + list(folder_path.glob('*.png')) + \
                     list(folder_path.glob('*.jpg')) + list(folder_path.glob('*.jpeg'))
        
        print(f"Found {len(image_files)} images in folder {folder_key} at {folder_path}")
        
        return {
            'session_id': None,  # Not needed for Elo rating
            'image_count': len(image_files),
            'path': str(folder_path)
        }
        
    except Exception as e:
        print(f"Error getting folder info for {folder_key}: {e}")
        return None


def get_elo_image(request, folder_key, filename):
    """Serve image from specific Elo rating pack (e.g., H_J_1 or H/J/1)"""
    try:
        # Django automatically decodes URL-encoded parameters when using <path:folder_key>
        # Handle both "H_J_1" (new) and "H/J/1" (old) formats
        aec_root = settings.AEC_RATER_DB_ROOT
        va_path = aec_root / 'VA'
        
        # Try new format first: "H_J_1" -> main="H", sub="J", pack="1"
        if '_' in folder_key and folder_key.count('_') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('_')
            folder_path = va_path / main_cat / sub_cat / pack_num
        # Try old format: "H/J/1" -> main="H", sub="J", pack="1"
        elif '/' in folder_key and folder_key.count('/') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('/')
            folder_path = va_path / main_cat / sub_cat / pack_num
        else:
            # Fallback: try direct search under VA structure
            folder_path = None
            for main_cat in va_path.iterdir():
                if main_cat.is_dir():
                    for sub_cat in main_cat.iterdir():
                        if sub_cat.is_dir():
                            potential_path = sub_cat / folder_key
                            if potential_path.exists():
                                folder_path = potential_path
                                break
        
        if not folder_path or not folder_path.exists():
            return HttpResponse(f'Pack folder not found: {folder_key}', status=404)
        
        print(f"Found {len(list(folder_path.glob('*.dcm')) + list(folder_path.glob('*.png')))} images in pack {folder_key} at {folder_path}")
        
        # Find the image file
        image_files = list(folder_path.glob('*.dcm')) + list(folder_path.glob('*.png')) + \
                     list(folder_path.glob('*.jpg')) + list(folder_path.glob('*.jpeg'))
        
        if not image_files:
            return HttpResponse('No images found in folder', status=404)
        
        # Sort files and find the requested one or use index
        image_files.sort(key=lambda x: x.name)
        
        # If filename is a number, use as index
        try:
            index = int(filename) - 1  # Convert to 0-based index
            if 0 <= index < len(image_files):
                image_path = image_files[index]
            else:
                return HttpResponse('Image index out of range', status=404)
        except ValueError:
            # Filename is not a number, search for exact match
            image_path = None
            for img_file in image_files:
                if img_file.name == filename:
                    image_path = img_file
                    break
            
            if not image_path:
                return HttpResponse('Image file not found', status=404)
        
        # Use the same image processing logic as get_image function
        # Import necessary modules here to avoid circular imports
        import pydicom
        import numpy as np
        from PIL import Image
        import io
        
        # Get windowing parameters from request
        window_center = request.GET.get('wc')
        window_width = request.GET.get('ww')
        
        # Load and process DICOM image
        if image_path.name.lower().endswith('.dcm'):
            ds = pydicom.dcmread(image_path)
            pixel_array = ds.pixel_array.astype(np.float32)
            
            # Apply HU conversion for CBCT data
            hu_slope = 0.122074
            hu_intercept = -1000.0
            
            # Check if DICOM has its own rescale parameters
            rescale_slope = getattr(ds, 'RescaleSlope', None)
            rescale_intercept = getattr(ds, 'RescaleIntercept', None)
            
            if rescale_slope is not None and rescale_intercept is not None:
                pixel_array = pixel_array * float(rescale_slope) + float(rescale_intercept)
            else:
                pixel_array = pixel_array * hu_slope + hu_intercept
            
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
                p1 = np.percentile(pixel_array, 1)
                p99 = np.percentile(pixel_array, 99)
                
                if p99 == p1:
                    p1 = np.min(pixel_array)
                    p99 = np.max(pixel_array)
                    
                    if p99 == p1:
                        p1 = p99 - 1
                
                pixel_array = np.clip(pixel_array, p1, p99)
                
                range_val = p99 - p1
                if range_val != 0:
                    pixel_array = ((pixel_array - p1) / range_val * 255).astype(np.uint8)
                else:
                    pixel_array = np.full_like(pixel_array, 128, dtype=np.uint8)
            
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
        print(f"Error serving Elo image: {e}")
        return HttpResponse('Internal server error', status=500)


def get_elo_pixel(request, folder_key, filename):
    """Get pixel value from Elo rating folder at specific coordinates"""
    try:
        # Django automatically decodes URL-encoded parameters when using <path:folder_key>
        # Get coordinates from query parameters
        x = int(request.GET.get('x', 0))
        y = int(request.GET.get('y', 0))
        
        # Find the folder path in AEC Rater DB - use same logic as get_elo_image
        aec_root = settings.AEC_RATER_DB_ROOT
        va_path = aec_root / 'VA'
        
        # Try new format first: "H_J_1" -> main="H", sub="J", pack="1"
        if '_' in folder_key and folder_key.count('_') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('_')
            folder_path = va_path / main_cat / sub_cat / pack_num
        # Try old format: "H/J/1" -> main="H", sub="J", pack="1"  
        elif '/' in folder_key and folder_key.count('/') == 2:
            main_cat, sub_cat, pack_num = folder_key.split('/')
            folder_path = va_path / main_cat / sub_cat / pack_num
        else:
            # Fallback: try direct path
            folder_path = aec_root / folder_key
        
        # If not found directly, try under VA subdirectories
        if not folder_path.exists():
            va_path = aec_root / 'VA'
            if va_path.exists():
                # Look for the folder in VA subdirectories
                for main_cat in va_path.iterdir():
                    if main_cat.is_dir():
                        for sub_cat in main_cat.iterdir():
                            if sub_cat.is_dir():
                                potential_path = sub_cat / folder_key
                                if potential_path.exists():
                                    folder_path = potential_path
                                    break
        
        if not folder_path.exists():
            return JsonResponse({'error': 'Folder not found'}, status=404)
        
        # Find the image file
        image_files = list(folder_path.glob('*.dcm')) + list(folder_path.glob('*.png')) + \
                     list(folder_path.glob('*.jpg')) + list(folder_path.glob('*.jpeg'))
        
        if not image_files:
            return JsonResponse({'error': 'No images found in folder'}, status=404)
        
        # Sort files and find the requested one or use index
        image_files.sort(key=lambda x: x.name)
        
        # If filename is a number, use as index
        try:
            index = int(filename) - 1  # Convert to 0-based index
            if 0 <= index < len(image_files):
                image_path = image_files[index]
            else:
                return JsonResponse({'error': 'Image index out of range'}, status=404)
        except ValueError:
            # Filename is not a number, search for exact match
            image_path = None
            for img_file in image_files:
                if img_file.name == filename:
                    image_path = img_file
                    break
            
            if not image_path:
                return JsonResponse({'error': 'Image file not found'}, status=404)
        
        # Read DICOM file and get pixel value (same logic as get_pixel_value)
        if image_path.name.lower().endswith('.dcm'):
            import pydicom
            import numpy as np
            
            dicom_data = pydicom.dcmread(image_path)
            pixel_array = dicom_data.pixel_array.astype(np.float32)
            
            # Apply HU conversion
            if hasattr(dicom_data, 'RescaleSlope') and hasattr(dicom_data, 'RescaleIntercept'):
                rescale_slope = dicom_data.RescaleSlope
                rescale_intercept = dicom_data.RescaleIntercept
                pixel_array = pixel_array * float(rescale_slope) + float(rescale_intercept)
            else:
                # Apply CBCT HU conversion
                hu_slope = 0.122074
                hu_intercept = -1000.0
                pixel_array = pixel_array * hu_slope + hu_intercept
            
            # Check if coordinates are valid
            if 0 <= x < pixel_array.shape[1] and 0 <= y < pixel_array.shape[0]:
                # Get HU value at the specified coordinates
                hu_value = round(float(pixel_array[y, x]))
                
                return JsonResponse({
                    'pixel_value': hu_value,
                    'x': x,
                    'y': y,
                    'image_width': pixel_array.shape[1],
                    'image_height': pixel_array.shape[0],
                    'is_hu_converted': True
                })
            else:
                return JsonResponse({'error': 'Coordinates out of bounds'}, status=400)
        else:
            return JsonResponse({'error': 'Not a DICOM file'}, status=400)
            
    except ValueError:
        return JsonResponse({'error': 'Invalid coordinates'}, status=400)
    except Exception as e:
        print(f"Error getting Elo pixel value: {e}")
        return JsonResponse({'error': 'Internal server error'}, status=500)
