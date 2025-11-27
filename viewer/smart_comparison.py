"""
Smart Comparison System for Medical Image Rater

This module implements transitive closure logic to reduce the number of 
comparisons needed by automatically inferring relationships.

If A > B and B > C, then A > C is automatically inferred, eliminating 
the need for direct A vs C comparison.
"""

from django.db import models
from django.contrib.auth.models import User
from django.db import transaction
from typing import Set, List, Dict, Optional, Tuple
import json
from datetime import datetime


class SmartComparisonManager(models.Manager):
    """Custom manager for smart comparison operations"""
    
    def get_non_implied_pairs(self, user: User, anatomy_type: str) -> List[Tuple[str, str]]:
        """
        Get pairs that haven't been compared and can't be inferred from existing comparisons.
        Returns list of (image_1_id, image_2_id) tuples.
        """
        # Get all comparisons for this user and anatomy type
        comparisons = self.filter(user=user, anatomy_type=anatomy_type)
        
        # Build worse_than relationships
        worse_than = {}
        for comp in comparisons:
            winner = comp.winner_image_id
            loser = comp.loser_image_id
            
            if winner not in worse_than:
                worse_than[winner] = set()
            worse_than[winner].add(loser)
        
        # Apply transitive closure
        self._apply_transitive_closure(worse_than)
        
        # Get all available image IDs for this anatomy type
        all_images = self._get_available_images(anatomy_type)
        
        # Find non-implied pairs (only within same anatomy area)
        candidates = []
        for i, img_a in enumerate(all_images):
            for img_b in all_images[i+1:]:
                # Check if relationship is already known
                a_beats_b = img_b in worse_than.get(img_a, set())
                b_beats_a = img_a in worse_than.get(img_b, set())
                
                if not a_beats_b and not b_beats_a:
                    # Only compare images from same anatomy area
                    parts_a = img_a.split('_')
                    parts_b = img_b.split('_')
                    
                    if (len(parts_a) >= 3 and len(parts_b) >= 3 and
                        parts_a[0] == parts_b[0] and parts_a[1] == parts_b[1]):
                        candidates.append((img_a, img_b))
        
        return candidates
    
    def _apply_transitive_closure(self, worse_than: Dict[str, Set[str]]) -> None:
        """Apply transitive closure: if A>B and B>C, then A>C"""
        changed = True
        while changed:
            changed = False
            for winner in list(worse_than.keys()):
                current_losers = worse_than[winner].copy()
                for loser in current_losers:
                    # Add all of loser's losers to winner's losers
                    if loser in worse_than:
                        new_losers = worse_than[loser] - worse_than[winner]
                        if new_losers:
                            worse_than[winner].update(new_losers)
                            changed = True
    
    def _get_available_images(self, anatomy_type: str) -> List[str]:
        """Get list of available image IDs for the given anatomy type (e.g., 'H/J')"""
        from django.conf import settings
        from pathlib import Path
        
        try:
            # Parse anatomy type (e.g., 'H/J' -> main='H', sub='J')
            if '/' in anatomy_type:
                main_category, sub_category = anatomy_type.split('/')
            else:
                print(f"Invalid anatomy_type format: {anatomy_type}")
                return []
            
            # Get VA folder path
            va_path = settings.AEC_RATER_DB_ROOT / 'VA'
            if not va_path.exists():
                return []
            
            image_ids = []
            
            # Look only at the specific anatomy area
            main_cat_dir = va_path / main_category
            if not main_cat_dir.exists():
                return []
                
            sub_cat_dir = main_cat_dir / sub_category
            if not sub_cat_dir.exists():
                return []
            
            # Check if both folder 1 and 2 exist
            folder_1 = sub_cat_dir / '1'
            folder_2 = sub_cat_dir / '2'
            
            if folder_1.exists() and folder_2.exists():
                # Check if there are DICOM files
                dcm_files_1 = list(folder_1.glob('*.dcm'))
                dcm_files_2 = list(folder_2.glob('*.dcm'))
                
                if dcm_files_1 and dcm_files_2:
                    # Add both folders as separate "images" to compare
                    image_ids.extend([
                        f"{main_category}_{sub_category}_1",
                        f"{main_category}_{sub_category}_2"
                    ])
            
            return image_ids
            
        except Exception as e:
            print(f"Error getting available images: {e}")
            return []


# HUOM: SmartComparison ja ComparisonProgress mallit on siirretty models.py tiedostoon
# Django ristiriitojen välttämiseksi

# Tämä luokka on poistettu käytöstä - käytä models.py:n SmartComparison mallia
class SmartComparisonLegacy:
    """
    Enhanced comparison model that tracks image quality rankings
    and automatically infers relationships using transitive closure.
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    anatomy_type = models.CharField(max_length=50)  # e.g., "H/J", "K/R"
    
    # The two images being compared
    winner_image_id = models.CharField(max_length=100)
    loser_image_id = models.CharField(max_length=100)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    confidence = models.IntegerField(default=1)  # 1-5 scale
    notes = models.TextField(blank=True)
    
    # Track if this was directly compared or inferred
    is_inferred = models.BooleanField(default=False)
    inferred_from = models.JSONField(null=True, blank=True)  # Track inference chain
    
    objects = SmartComparisonManager()
    
    class Meta:
        unique_together = ['user', 'winner_image_id', 'loser_image_id']
        ordering = ['-created_at']
    
    def __str__(self):
        inference_text = " (inferred)" if self.is_inferred else ""
        return f"{self.winner_image_id} > {self.loser_image_id}{inference_text}"
    
    @classmethod
    @transaction.atomic
    def record_comparison(cls, user: User, winner_id: str, loser_id: str, 
                         anatomy_type: str, confidence: int = 1, notes: str = "") -> List['SmartComparison']:
        """
        Record a comparison result and automatically create inferred comparisons.
        Returns list of all comparisons created (direct + inferred).
        """
        # Create the direct comparison
        direct_comp = cls.objects.create(
            user=user,
            anatomy_type=anatomy_type,
            winner_image_id=winner_id,
            loser_image_id=loser_id,
            confidence=confidence,
            notes=notes,
            is_inferred=False
        )
        
        created_comparisons = [direct_comp]
        
        # Now apply transitive closure to create inferred comparisons
        inferred_comps = cls._create_inferred_comparisons(user, anatomy_type, winner_id, loser_id)
        created_comparisons.extend(inferred_comps)
        
        return created_comparisons
    
    @classmethod
    def _create_inferred_comparisons(cls, user: User, anatomy_type: str, 
                                   new_winner: str, new_loser: str) -> List['SmartComparison']:
        """
        Create inferred comparisons based on transitive closure.
        If A > B (new) and B > C (existing), create A > C (inferred).
        If X > A (existing) and A > B (new), create X > B (inferred).
        """
        inferred = []
        
        # Get existing comparisons for this user and anatomy type
        existing = cls.objects.filter(user=user, anatomy_type=anatomy_type)
        
        # Case 1: new_winner > new_loser, and new_loser > others
        # So new_winner > others (transitively)
        losers_of_new_loser = existing.filter(winner_image_id=new_loser).values_list('loser_image_id', flat=True)
        for indirect_loser in losers_of_new_loser:
            # Check if this relationship doesn't already exist
            if not cls.objects.filter(user=user, winner_image_id=new_winner, loser_image_id=indirect_loser).exists():
                inferred_comp = cls.objects.create(
                    user=user,
                    anatomy_type=anatomy_type,
                    winner_image_id=new_winner,
                    loser_image_id=indirect_loser,
                    is_inferred=True,
                    inferred_from={
                        'rule': 'transitive',
                        'chain': [new_winner, new_loser, indirect_loser],
                        'created_from': f"{new_winner} > {new_loser}"
                    }
                )
                inferred.append(inferred_comp)
        
        # Case 2: others > new_winner, and new_winner > new_loser
        # So others > new_loser (transitively)  
        winners_over_new_winner = existing.filter(loser_image_id=new_winner).values_list('winner_image_id', flat=True)
        for indirect_winner in winners_over_new_winner:
            # Check if this relationship doesn't already exist
            if not cls.objects.filter(user=user, winner_image_id=indirect_winner, loser_image_id=new_loser).exists():
                inferred_comp = cls.objects.create(
                    user=user,
                    anatomy_type=anatomy_type,
                    winner_image_id=indirect_winner,
                    loser_image_id=new_loser,
                    is_inferred=True,
                    inferred_from={
                        'rule': 'transitive',
                        'chain': [indirect_winner, new_winner, new_loser],
                        'created_from': f"{new_winner} > {new_loser}"
                    }
                )
                inferred.append(inferred_comp)
        
        return inferred
    
    @classmethod
    def get_ranking(cls, user: User, anatomy_type: str) -> List[Dict]:
        """
        Get the current ranking of images based on comparisons.
        Returns list of images ordered from best to worst with scores.
        """
        comparisons = cls.objects.filter(user=user, anatomy_type=anatomy_type)
        
        # Count wins and losses for each image
        scores = {}
        all_images = set()
        
        for comp in comparisons:
            winner, loser = comp.winner_image_id, comp.loser_image_id
            all_images.add(winner)
            all_images.add(loser)
            
            if winner not in scores:
                scores[winner] = {'wins': 0, 'losses': 0}
            if loser not in scores:
                scores[loser] = {'wins': 0, 'losses': 0}
            
            scores[winner]['wins'] += 1
            scores[loser]['losses'] += 1
        
        # Calculate ranking score (wins - losses)
        ranking = []
        for image_id in all_images:
            score_data = scores.get(image_id, {'wins': 0, 'losses': 0})
            net_score = score_data['wins'] - score_data['losses']
            ranking.append({
                'image_id': image_id,
                'wins': score_data['wins'],
                'losses': score_data['losses'],
                'net_score': net_score
            })
        
        # Sort by net score (descending)
        ranking.sort(key=lambda x: x['net_score'], reverse=True)
        return ranking


# Tämä luokka on poistettu käytöstä - käytä models.py:n ComparisonProgress mallia
class ComparisonProgressLegacy:
    """Track user's comparison progress for each anatomy type"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    anatomy_type = models.CharField(max_length=50)
    total_possible_comparisons = models.IntegerField()
    direct_comparisons_made = models.IntegerField(default=0)
    inferred_comparisons = models.IntegerField(default=0)
    completion_percentage = models.FloatField(default=0.0)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'anatomy_type']
    
    def update_progress(self):
        """Update progress statistics"""
        user_comparisons = SmartComparison.objects.filter(
            user=self.user, 
            anatomy_type=self.anatomy_type
        )
        
        self.direct_comparisons_made = user_comparisons.filter(is_inferred=False).count()
        self.inferred_comparisons = user_comparisons.filter(is_inferred=True).count()
        
        # Calculate how many unique pairs have been resolved (directly or inferred)
        all_pairs = SmartComparison.objects.get_non_implied_pairs(self.user, self.anatomy_type)
        remaining_pairs = len(all_pairs)
        
        if self.total_possible_comparisons > 0:
            resolved_pairs = self.total_possible_comparisons - remaining_pairs
            self.completion_percentage = (resolved_pairs / self.total_possible_comparisons) * 100
        
        self.save()