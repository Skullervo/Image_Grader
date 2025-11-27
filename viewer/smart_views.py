"""
Enhanced views for smart comparison system
"""

from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.db import transaction
import json
import random
from typing import Optional

from .models import AnatomySession, SmartComparison, ComparisonProgress


@login_required
def smart_comparison_view(request):
    """
    Main smart comparison interface that shows intelligently selected pairs
    """
    # Get or create anatomy session
    anatomy_type = request.GET.get('anatomy_type', 'H/J')  # Default to H/J
    
    # Get user's progress for this anatomy type
    progress, created = ComparisonProgress.objects.get_or_create(
        user=request.user,
        anatomy_type=anatomy_type,
        defaults={'total_possible_comparisons': _calculate_total_possible_comparisons(anatomy_type)}
    )
    
    # Get next comparison pair
    non_implied_pairs = SmartComparison.objects.get_non_implied_pairs(request.user, anatomy_type)
    
    context = {
        'anatomy_type': anatomy_type,
        'progress': progress,
        'remaining_pairs': len(non_implied_pairs),
        'has_more_comparisons': len(non_implied_pairs) > 0,
        'current_ranking': SmartComparison.get_ranking(request.user, anatomy_type)
    }
    
    return render(request, 'viewer/smart_comparison.html', context)


@login_required
@require_POST  
def get_next_comparison_pair(request):
    """
    AJAX endpoint to get the next intelligently selected comparison pair
    """
    try:
        data = json.loads(request.body)
        anatomy_type = data.get('anatomy_type', 'H/J')
        
        # Get available non-implied pairs
        non_implied_pairs = SmartComparison.objects.get_non_implied_pairs(request.user, anatomy_type)
        
        print(f"DEBUG: Found {len(non_implied_pairs)} non-implied pairs for {anatomy_type}")
        if non_implied_pairs:
            print(f"DEBUG: First few pairs: {non_implied_pairs[:5]}")
        
        if not non_implied_pairs:
            return JsonResponse({
                'success': False,
                'message': 'Kaikki vertailut on tehty! Automaattinen päättely on selvittänyt loput suhteet.',
                'all_complete': True
            })
        
        # Select a random pair from remaining possibilities
        image_1_id, image_2_id = random.choice(non_implied_pairs)
        print(f"DEBUG: Selected pair: {image_1_id} vs {image_2_id}")
        
        # Create or get anatomy session for this comparison
        session_data = _create_session_for_comparison(image_1_id, image_2_id)
        
        if not session_data:
            return JsonResponse({
                'success': False,
                'message': 'Kuvatiedostoja ei löytynyt',
                'error': 'image_not_found'
            })
        
        return JsonResponse({
            'success': True,
            'pair': {
                'image_1': {
                    'id': image_1_id,
                    'session_id': session_data['session_id'],
                    'folder': session_data['folder_1'],
                    'main_category': session_data['main_category'],
                    'sub_category': session_data['sub_category']
                },
                'image_2': {
                    'id': image_2_id,
                    'session_id': session_data['session_id'],
                    'folder': session_data['folder_2'], 
                    'main_category': session_data['main_category'],
                    'sub_category': session_data['sub_category']
                }
            },
            'remaining_pairs': len(non_implied_pairs) - 1
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Virhe haettaessa seuraavaa paria: {str(e)}',
            'error': 'server_error'
        })


@login_required
@require_POST
def record_smart_comparison(request):
    """
    AJAX endpoint to record a comparison result with smart inference
    """
    try:
        data = json.loads(request.body)
        print(f"DEBUG record_smart_comparison: Received data: {data}")
        
        winner_id = data.get('winner_id')
        loser_id = data.get('loser_id')
        anatomy_type = data.get('anatomy_type')
        confidence = data.get('confidence', 1)
        notes = data.get('notes', '')
        
        print(f"DEBUG: winner_id={winner_id}, loser_id={loser_id}, anatomy_type={anatomy_type}")
        
        if not all([winner_id, loser_id, anatomy_type]):
            return JsonResponse({
                'success': False,
                'message': 'Puuttuvia tietoja vertailun tallentamiseksi'
            })
        
        # Record the comparison and get all created comparisons (direct + inferred)
        print(f"DEBUG: About to call SmartComparison.record_comparison")
        try:
            with transaction.atomic():
                created_comparisons = SmartComparison.record_comparison(
                    user=request.user,
                    winner_id=winner_id,
                    loser_id=loser_id,
                    anatomy_type=anatomy_type,
                    confidence=confidence,
                    notes=notes
                )
                print(f"DEBUG: record_comparison returned {len(created_comparisons)} comparisons")
        except Exception as e:
            print(f"DEBUG: Error in record_comparison: {e}")
            import traceback
            traceback.print_exc()
            raise
            
            # Update progress
            progress, created = ComparisonProgress.objects.get_or_create(
                user=request.user,
                anatomy_type=anatomy_type,
                defaults={'total_possible_comparisons': _calculate_total_possible_comparisons(anatomy_type)}
            )
            print(f"DEBUG: Progress object: {progress}, created: {created}")
            progress.update_progress()
            print(f"DEBUG: Progress after update: {progress.completion_percentage}%")
        
        # Prepare summary of what was learned
        direct_count = len([c for c in created_comparisons if not c.is_inferred])
        inferred_count = len([c for c in created_comparisons if c.is_inferred])
        
        inferred_relationships = []
        for comp in created_comparisons:
            if comp.is_inferred:
                chain = []
                if comp.inferred_from and isinstance(comp.inferred_from, dict):
                    chain = comp.inferred_from.get('chain', [])
                
                inferred_relationships.append({
                    'winner': comp.winner_image_id,
                    'loser': comp.loser_image_id,
                    'chain': chain
                })
        
        response_data = {
            'success': True,
            'message': f'Vertailu tallennettu! Opittiin {direct_count} suora ja {inferred_count} pääteltävä suhde.',
            'statistics': {
                'direct_comparisons': direct_count,
                'inferred_comparisons': inferred_count,
                'total_comparisons_made': progress.direct_comparisons_made,
                'completion_percentage': progress.completion_percentage,
                'inferred_relationships': inferred_relationships
            }
        }
        print(f"DEBUG: Sending response: {response_data}")
        return JsonResponse(response_data)
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'Virhe tallentaessa vertailua: {str(e)}'
        })


@login_required
def get_smart_ranking(request):
    """
    AJAX endpoint to get current ranking for an anatomy type
    """
    anatomy_type = request.GET.get('anatomy_type', 'H/J')
    
    try:
        ranking = SmartComparison.get_ranking(request.user, anatomy_type)
        progress = ComparisonProgress.objects.get(user=request.user, anatomy_type=anatomy_type)
        
        return JsonResponse({
            'success': True,
            'ranking': ranking,
            'progress': {
                'direct_comparisons': progress.direct_comparisons_made,
                'inferred_comparisons': progress.inferred_comparisons,
                'completion_percentage': progress.completion_percentage
            }
        })
        
    except ComparisonProgress.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': 'Ei vertailutietoja tälle anatomian alueelle'
        })


def _calculate_total_possible_comparisons(anatomy_type: str) -> int:
    """
    Calculate total number of possible comparisons for an anatomy type.
    For n images, this is n*(n-1)/2 pairs.
    """
    try:
        # Get available images for this anatomy type  
        available_images = SmartComparison.objects._get_available_images(anatomy_type)
        n = len(available_images)
        return n * (n - 1) // 2 if n > 1 else 0
    except:
        return 0  # Default fallback


def _create_session_for_comparison(image_1_id: str, image_2_id: str) -> Optional[dict]:
    """
    Create an anatomy session for comparing two specific image IDs.
    Returns session data with ID and folder info.
    """
    try:
        # Parse image IDs (e.g., "H_J_1" and "H_J_2")
        parts_1 = image_1_id.split('_')
        parts_2 = image_2_id.split('_')
        
        if len(parts_1) != 3 or len(parts_2) != 3:
            return None
            
        main_1, sub_1, folder_1 = parts_1
        main_2, sub_2, folder_2 = parts_2
        
        # They should be from the same anatomy area
        if main_1 != main_2 or sub_1 != sub_2:
            return None
            
        # Get or create anatomy session (use filter first to avoid duplicate issues)
        session = AnatomySession.objects.filter(
            main_category=main_1,
            sub_category=sub_1
        ).first()
        
        if not session:
            # Create new session with proper anatomy_path
            from django.conf import settings
            anatomy_path = settings.AEC_RATER_DB_ROOT / 'VA' / main_1 / sub_1
            session = AnatomySession.objects.create(
                main_category=main_1,
                sub_category=sub_1,
                anatomy_path=str(anatomy_path)
            )
        
        return {
            'session_id': session.id,
            'main_category': main_1,
            'sub_category': sub_1,
            'folder_1': folder_1,
            'folder_2': folder_2
        }
        
    except Exception as e:
        print(f"Error creating session for comparison {image_1_id} vs {image_2_id}: {e}")
        return None


def _get_image_data_for_id(image_id: str, anatomy_type: str) -> Optional[dict]:
    """
    Get image data (path, slice count) for a given image ID.
    This needs to be customized based on your image organization.
    """
    try:
        # Parse image_id (e.g., "H_J_1" -> main=H, sub=J, folder=1)
        parts = image_id.split('_')
        if len(parts) != 3:
            return None
        
        main_category, sub_category, folder = parts
        
        # Find matching anatomy session
        session = AnatomySession.objects.filter(
            main_category=main_category,
            sub_category=sub_category
        ).first()
        
        if not session:
            return None
        
        # Get image pairs for this session
        image_pairs = session.get_image_pairs()
        if not image_pairs:
            return None
        
        # Return data for the specified folder
        if folder == '1':
            return {
                'path': image_pairs[0]['path_1'] if image_pairs else '',
                'slice_count': len(image_pairs)
            }
        elif folder == '2':
            return {
                'path': image_pairs[0]['path_2'] if image_pairs else '',
                'slice_count': len(image_pairs)
            }
        
        return None
        
    except Exception as e:
        print(f"Error getting image data for {image_id}: {e}")
        return None