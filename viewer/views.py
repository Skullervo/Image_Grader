from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.contrib.auth import authenticate, login
from django.contrib import messages
from django.utils import timezone
from .models import AnatomySession, ImagePair, ComparisonSession, ImageComparison, EloRatingSession, EloComparison
from .forms import CustomUserCreationForm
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
                'error': 'No suitable anatomy regions found'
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
            'session_id': session.id,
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
            
            # Apply HU conversion for CBCT data
            # Based on global intensity analysis: 0-32767 range
            # Convert to HU scale: slope = 0.122074, intercept = -1000.0
            hu_slope = 0.122074
            hu_intercept = -1000.0
            
            # Check if DICOM has its own rescale parameters
            rescale_slope = getattr(ds, 'RescaleSlope', None)
            rescale_intercept = getattr(ds, 'RescaleIntercept', None)
            
            if rescale_slope is not None and rescale_intercept is not None:
                # Use DICOM rescale parameters if available
                pixel_array = pixel_array * float(rescale_slope) + float(rescale_intercept)
            else:
                # Apply our CBCT HU conversion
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
                # Use 1st and 99th percentile to avoid outliers
                p1 = np.percentile(pixel_array, 1)
                p99 = np.percentile(pixel_array, 99)
                
                # Avoid division by zero
                if p99 == p1:
                    # Use full range if percentiles are the same
                    p1 = np.min(pixel_array)
                    p99 = np.max(pixel_array)
                    
                    # If still the same, create a small range
                    if p99 == p1:
                        p1 = p99 - 1
                
                pixel_array = np.clip(pixel_array, p1, p99)
                
                # Safe division check
                range_val = p99 - p1
                if range_val != 0:
                    pixel_array = ((pixel_array - p1) / range_val * 255).astype(np.uint8)
                else:
                    # Fallback: set all pixels to middle gray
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
            pixel_array = dicom_data.pixel_array.astype(np.float32)
            
            # Apply HU conversion (same as in get_image function)
            # Check for DICOM rescale parameters first
            if hasattr(dicom_data, 'RescaleSlope') and hasattr(dicom_data, 'RescaleIntercept'):
                rescale_slope = dicom_data.RescaleSlope
                rescale_intercept = dicom_data.RescaleIntercept
                pixel_array = pixel_array * float(rescale_slope) + float(rescale_intercept)
            else:
                # Apply our CBCT HU conversion (0-32767 → -1000 to +3000 HU)
                hu_slope = 0.122074
                hu_intercept = -1000.0
                pixel_array = pixel_array * hu_slope + hu_intercept
            
            # Check if coordinates are valid
            if 0 <= x < pixel_array.shape[1] and 0 <= y < pixel_array.shape[0]:
                # Get HU value at the specified coordinates
                hu_value = round(float(pixel_array[y, x]))  # Round to integer
                
                return JsonResponse({
                    'pixel_value': hu_value,  # Now returns rounded HU value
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
    except AnatomySession.DoesNotExist:
        return JsonResponse({'error': 'Session not found'}, status=404)


# Comparison System Views

@login_required
def submit_comparison(request):
    """Submit comparison result - requires user authentication"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        data = json.loads(request.body)
        
        # User must be authenticated
        user = request.user
        
        # Get or create comparison session
        comparison_session_id = data.get('comparison_session_id')
        if comparison_session_id:
            try:
                comparison_session = ComparisonSession.objects.get(
                    id=comparison_session_id,
                    user=user,
                    is_completed=False
                )
            except ComparisonSession.DoesNotExist:
                comparison_session = ComparisonSession.objects.create(user=user)
        else:
            # Create new session if not provided
            comparison_session = ComparisonSession.objects.create(user=user)
        
        # Get anatomy session
        anatomy_session = get_object_or_404(
            AnatomySession, 
            id=data['anatomy_session_id']
        )
        
        # Create comparison record
        comparison = ImageComparison.objects.create(
            comparison_session=comparison_session,
            anatomy_session=anatomy_session,
            image_1_path=data['image_1_path'],
            image_2_path=data['image_2_path'],
            slice_number=data['slice_number'],
            winner=data['winner'],
            notes=data.get('notes', '')
        )
        
        return JsonResponse({
            'success': True,
            'comparison_id': comparison.id,
            'comparison_session_id': comparison_session.id,
            'message': 'Comparison saved successfully'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Error saving comparison: {str(e)}'
        })


@login_required
def start_comparison_session(request):
    """Start a new comparison session - requires authentication"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        # Create new comparison session for authenticated user
        session = ComparisonSession.objects.create(user=request.user)
        
        return JsonResponse({
            'success': True,
            'session_id': session.id,
            'message': 'Comparison session started'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Error starting session: {str(e)}'
        })


@login_required
def finish_comparison_session(request):
    """Mark comparison session as completed - requires authentication"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST method required'}, status=405)
    
    try:
        data = json.loads(request.body)
        
        # Get and complete comparison session for authenticated user
        comparison_session = get_object_or_404(
            ComparisonSession, 
            id=data['comparison_session_id'],
            user=request.user,
            is_completed=False
        )
        
        comparison_session.is_completed = True
        comparison_session.completed_at = timezone.now()
        comparison_session.save()
        
        # Get session statistics
        stats = comparison_session.get_statistics()
        
        return JsonResponse({
            'success': True,
            'statistics': stats,
            'message': 'Comparison session completed'
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': f'Error finishing session: {str(e)}'
        })


@login_required
def comparison_results(request):
    """View comparison results and statistics"""
    # Get all sessions (both completed and in-progress) that have comparisons
    user_sessions = ComparisonSession.objects.filter(
        user=request.user,
        imagecomparison__isnull=False
    ).distinct().order_by('-created_at')
    
    # Overall statistics
    all_comparisons = ImageComparison.objects.filter(
        comparison_session__user=request.user
    )
    
    total_comparisons = all_comparisons.count()
    dataset_1_wins = all_comparisons.filter(winner=1).count()
    dataset_2_wins = all_comparisons.filter(winner=2).count()
    
    overall_stats = {
        'total_comparisons': total_comparisons,
        'dataset_1_wins': dataset_1_wins,
        'dataset_2_wins': dataset_2_wins,
        'dataset_1_percentage': (dataset_1_wins / total_comparisons * 100) if total_comparisons > 0 else 0,
        'dataset_2_percentage': (dataset_2_wins / total_comparisons * 100) if total_comparisons > 0 else 0,
    }
    
    context = {
        'sessions': user_sessions,
        'overall_stats': overall_stats,
        'recent_comparisons': all_comparisons.order_by('-comparison_time')[:20]
    }
    
    return render(request, 'viewer/results.html', context)


@login_required
def export_comparison_data(request):
    """Export comparison data as JSON"""
    user_comparisons = ImageComparison.objects.filter(
        comparison_session__user=request.user
    ).select_related('anatomy_session', 'comparison_session')
    
    export_data = []
    for comp in user_comparisons:
        export_data.append({
            'comparison_id': comp.id,
            'session_id': comp.comparison_session.id,
            'anatomy': f"{comp.anatomy_session.main_category}/{comp.anatomy_session.sub_category}",
            'slice_number': comp.slice_number,
            'image_1_path': comp.image_1_path,
            'image_2_path': comp.image_2_path,
            'winner': comp.winner,
            'winner_name': 'Dataset 1' if comp.winner == 1 else 'Dataset 2',
            'comparison_time': comp.comparison_time.isoformat(),
            'notes': comp.notes
        })
    
    response = JsonResponse({
        'user': request.user.username,
        'export_time': timezone.now().isoformat(),
        'total_comparisons': len(export_data),
        'comparisons': export_data
    }, json_dumps_params={'indent': 2})
    
    response['Content-Disposition'] = f'attachment; filename="comparison_data_{request.user.username}.json"'
    return response


def register(request):
    """User registration view"""
    if request.method == 'POST':
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            messages.success(request, f'Account created for {user.username}! You can now log in.')
            return redirect('viewer:login')
    else:
        form = CustomUserCreationForm()
    
    return render(request, 'registration/register.html', {'form': form})


def custom_login_view(request):
    """Custom login view with registration link"""
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            messages.success(request, f'Welcome back, {user.username}!')
            return redirect('viewer:index')
        else:
            messages.error(request, 'Invalid username or password.')
    
    return render(request, 'registration/login.html')


@login_required
def elo_results(request):
    """View Elo-Rating results and statistics"""
    
    # Get or create Elo session for this user
    elo_session, created = EloRatingSession.objects.get_or_create(
        user=request.user,
        defaults={
            'folder_ratings': {},
            'is_converged': False
        }
    )
    
    # Get all Elo comparisons for this user
    elo_comparisons = EloComparison.objects.filter(
        session=elo_session
    ).order_by('-created_at')

    # Build lightweight recent comparison data with explicit winner/loser names
    recent_comparisons = []
    for comparison in elo_comparisons[:20]:
        loser_folder = comparison.folder_2_key if comparison.winner_key == comparison.folder_1_key else comparison.folder_1_key
        recent_comparisons.append({
            'winner_folder': comparison.winner_key,
            'loser_folder': loser_folder,
            'created_at': comparison.created_at,
        })
    
    # Calculate folder rankings from current session
    folder_ratings = []
    if elo_session.folder_ratings:
        for folder_key, rating_data in elo_session.folder_ratings.items():
            # Check if rating_data has the expected structure (uses 'mu' not 'rating')
            if isinstance(rating_data, dict) and 'mu' in rating_data:
                folder_ratings.append({
                    'folder': folder_key,
                    'rating': round(rating_data['mu'], 1),
                    'deviation': round(rating_data.get('sigma', 0), 1),
                    'volatility': round(rating_data.get('phi', 0), 4),
                    'comparisons': len([c for c in elo_comparisons if folder_key in [c.folder_1_key, c.folder_2_key]])
                })
    
    # Sort by rating (highest first)
    folder_ratings.sort(key=lambda x: x['rating'], reverse=True)
    
    # Overall statistics
    total_comparisons = elo_comparisons.count()
    converged = elo_session.is_converged if hasattr(elo_session, 'is_converged') else False
    
    # Anatomy distribution - EloComparison doesn't have anatomy_type field
    # We'll skip this for now or could be implemented differently later
    anatomy_stats = {}
    
    context = {
        'elo_session': elo_session,
        'folder_ratings': folder_ratings,
        'recent_comparisons': recent_comparisons,
        'total_comparisons': total_comparisons,
        'converged': converged,
        'anatomy_stats': anatomy_stats,
    }
    
    return render(request, 'viewer/elo_results.html', context)
