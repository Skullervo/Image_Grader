from django.db import models
import os
import random
import json
from pathlib import Path
from django.conf import settings
from django.contrib.auth.models import User


class AnatomySession(models.Model):
    """Model for anatomy viewing sessions with randomized selections"""
    main_category = models.CharField(max_length=10)  # H or K
    sub_category = models.CharField(max_length=10)   # J, R, T, etc.
    anatomy_path = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.main_category}/{self.sub_category}"
    
    @classmethod
    def create_random_session(cls):
        """Create a new random anatomy session"""
        
        try:
            # Get VA folder path
            va_path = settings.AEC_RATER_DB_ROOT / 'VA'
            if not va_path.exists():
                return None
            
            # Get main categories (H, K)
            main_categories = [d.name for d in va_path.iterdir() if d.is_dir()]
            if not main_categories:
                return None
            
            # Randomly select main category
            main_category = random.choice(main_categories)
            main_path = va_path / main_category
            
            # Get sub categories (J, R, T, etc.)
            sub_categories = [d.name for d in main_path.iterdir() if d.is_dir()]
            if not sub_categories:
                return None
            
            # Randomly select sub category
            sub_category = random.choice(sub_categories)
            anatomy_path = main_path / sub_category
            
            # Verify folders 1 and 2 exist
            folder_1 = anatomy_path / '1'
            folder_2 = anatomy_path / '2'
            
            if folder_1.exists() and folder_2.exists():
                session = cls.objects.create(
                    main_category=main_category,
                    sub_category=sub_category,
                    anatomy_path=str(anatomy_path)
                )
                return session
            
            return None
            
        except Exception as e:
            print(f"Error creating random session: {e}")
            return None
    
    def get_image_pairs(self):
        """Get image pairs from folders 1 and 2"""
        try:
            folder_1 = Path(self.anatomy_path) / '1'
            folder_2 = Path(self.anatomy_path) / '2'
            
            # Get DICOM files from both folders
            images_1 = sorted([f.name for f in folder_1.iterdir() 
                             if f.is_file() and f.suffix.lower() == '.dcm'])
            images_2 = sorted([f.name for f in folder_2.iterdir() 
                             if f.is_file() and f.suffix.lower() == '.dcm'])
            
            # Create pairs with full path info
            image_pairs = []
            max_images = min(len(images_1), len(images_2))
            
            for i in range(max_images):
                image_pairs.append({
                    'slice_number': i,
                    'image_1': images_1[i],
                    'image_2': images_2[i],
                    'path_1': f"AEC Rater DB/VA/{self.main_category}/{self.sub_category}/1/{images_1[i]}",
                    'path_2': f"AEC Rater DB/VA/{self.main_category}/{self.sub_category}/2/{images_2[i]}"
                })
            
            return image_pairs
            
        except Exception as e:
            print(f"Error getting image pairs: {e}")
            return []


class ImagePair(models.Model):
    """Model for image pairs from folders 1 and 2"""
    anatomy_session = models.ForeignKey(AnatomySession, on_delete=models.CASCADE, null=True, blank=True)
    image_1_path = models.CharField(max_length=255)
    image_2_path = models.CharField(max_length=255)
    slice_number = models.IntegerField()
    
    class Meta:
        unique_together = ['anatomy_session', 'slice_number']
        ordering = ['slice_number']
    
    def __str__(self):
        return f"{self.anatomy_session} - Slice {self.slice_number}"


class ComparisonSession(models.Model):
    """Model for a comparison session where user compares multiple image pairs"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    is_completed = models.BooleanField(default=False)
    
    def __str__(self):
        return f"Comparison Session {self.id} by {self.user.username}"
    
    def get_statistics(self):
        """Get statistics for this comparison session"""
        comparisons = self.imagecomparison_set.all()
        total_comparisons = comparisons.count()
        dataset_1_wins = comparisons.filter(winner=1).count()
        dataset_2_wins = comparisons.filter(winner=2).count()
        
        return {
            'total_comparisons': total_comparisons,
            'dataset_1_wins': dataset_1_wins,
            'dataset_2_wins': dataset_2_wins,
            'dataset_1_percentage': (dataset_1_wins / total_comparisons * 100) if total_comparisons > 0 else 0,
            'dataset_2_percentage': (dataset_2_wins / total_comparisons * 100) if total_comparisons > 0 else 0,
        }


class ImageComparison(models.Model):
    """Model for individual image comparison results"""
    WINNER_CHOICES = [
        (1, 'Dataset 1 (Folder 1)'),
        (2, 'Dataset 2 (Folder 2)'),
    ]
    
    comparison_session = models.ForeignKey(ComparisonSession, on_delete=models.CASCADE)
    anatomy_session = models.ForeignKey(AnatomySession, on_delete=models.CASCADE)
    image_pair = models.ForeignKey(ImagePair, on_delete=models.CASCADE, null=True, blank=True)
    
    # Store the compared images
    image_1_path = models.CharField(max_length=500)
    image_2_path = models.CharField(max_length=500)
    slice_number = models.IntegerField()
    
    # Comparison result
    winner = models.IntegerField(choices=WINNER_CHOICES)
    comparison_time = models.DateTimeField(auto_now_add=True)
    
    # Optional: store additional comparison data
    notes = models.TextField(blank=True)
    
    class Meta:
        ordering = ['-comparison_time']
    
    def __str__(self):
        winner_text = "Dataset 1" if self.winner == 1 else "Dataset 2"
        return f"{self.anatomy_session} - Slice {self.slice_number} - Winner: {winner_text}"


class SmartComparisonManager(models.Manager):
    """Custom manager for SmartComparison with intelligent pair selection"""
    
    def get_non_implied_pairs(self, user, anatomy_type):
        """Get pairs that still need direct comparison (not inferrable)"""
        # Get all comparisons for this user and anatomy type
        comparisons = self.filter(user=user, anatomy_type=anatomy_type)
        
        # Import the logic manager
        from .smart_comparison import SmartComparisonManager as LogicManager
        logic_manager = LogicManager()
        
        # Build worse_than relationships from existing comparisons
        worse_than = {}
        for comp in comparisons:
            winner = comp.winner_image_id
            loser = comp.loser_image_id
            
            if winner not in worse_than:
                worse_than[winner] = set()
            worse_than[winner].add(loser)
        
        # Apply transitive closure
        logic_manager._apply_transitive_closure(worse_than)
        
        # Get all available image IDs for this anatomy type
        all_images = logic_manager._get_available_images(anatomy_type)
        
        # Find non-implied pairs
        candidates = []
        for i, img_a in enumerate(all_images):
            for img_b in all_images[i+1:]:
                # Check if relationship is already known (either direction)
                a_beats_b = img_b in worse_than.get(img_a, set())
                b_beats_a = img_a in worse_than.get(img_b, set())
                
                if not a_beats_b and not b_beats_a:
                    candidates.append((img_a, img_b))
        
        return candidates


class SmartComparison(models.Model):
    """Model for smart comparison results with transitive inference"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    winner_image_id = models.CharField(max_length=50)
    loser_image_id = models.CharField(max_length=50)
    anatomy_type = models.CharField(max_length=10)  # e.g., 'H/J'
    confidence = models.FloatField(default=1.0)
    is_inferred = models.BooleanField(default=False)  # True if inferred through transitive closure
    inferred_from = models.JSONField(null=True, blank=True)  # Store inference chain
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    objects = SmartComparisonManager()
    
    class Meta:
        unique_together = ['user', 'winner_image_id', 'loser_image_id', 'anatomy_type']
        ordering = ['-created_at']
    
    def __str__(self):
        inference_marker = " (inferred)" if self.is_inferred else ""
        return f"{self.anatomy_type}: {self.winner_image_id} > {self.loser_image_id}{inference_marker}"
    
    @classmethod
    def record_comparison(cls, user, winner_id, loser_id, anatomy_type, confidence=1.0, notes=""):
        """
        Record a comparison and apply transitive inference
        Returns list of all comparisons created (direct + inferred)
        """
        from .smart_comparison import SmartComparisonManager
        
        # Create direct comparison
        direct_comparison, created = cls.objects.get_or_create(
            user=user,
            winner_image_id=winner_id,
            loser_image_id=loser_id,
            anatomy_type=anatomy_type,
            defaults={
                'confidence': confidence,
                'notes': notes,
                'is_inferred': False
            }
        )
        
        created_comparisons = [direct_comparison] if created else []
        
        # Apply transitive inference
        manager = SmartComparisonManager()
        all_comparisons = list(cls.objects.filter(user=user, anatomy_type=anatomy_type))
        
        # Build relationships from existing comparisons
        relationships = {}
        for comp in all_comparisons:
            relationships[comp.winner_image_id] = relationships.get(comp.winner_image_id, set())
            relationships[comp.winner_image_id].add(comp.loser_image_id)
        
        # Apply transitive closure to find new inferred relationships
        # Note: _apply_transitive_closure modifies relationships in-place and returns None
        manager._apply_transitive_closure(relationships)
        
        # Create inferred comparisons from the updated relationships
        for winner, losers in relationships.items():
            for loser in losers:
                # Check if this relationship already exists
                if not cls.objects.filter(
                    user=user,
                    winner_image_id=winner,
                    loser_image_id=loser,
                    anatomy_type=anatomy_type
                ).exists():
                    # Create inferred comparison
                    inferred_comp = cls.objects.create(
                        user=user,
                        winner_image_id=winner,
                        loser_image_id=loser,
                        anatomy_type=anatomy_type,
                        confidence=0.9,  # Lower confidence for inferred
                        is_inferred=True,
                        inferred_from={'source': 'transitive_closure'}
                    )
                    created_comparisons.append(inferred_comp)
        
        return created_comparisons
    
    @classmethod
    def get_ranking(cls, user, anatomy_type):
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


class ComparisonProgress(models.Model):
    """Track progress of smart comparison for each user and anatomy type"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    anatomy_type = models.CharField(max_length=10)
    direct_comparisons_made = models.IntegerField(default=0)
    inferred_comparisons = models.IntegerField(default=0)
    total_possible_comparisons = models.IntegerField(default=0)
    completion_percentage = models.FloatField(default=0.0)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['user', 'anatomy_type']
    
    def __str__(self):
        return f"{self.user.username} - {self.anatomy_type} - {self.completion_percentage:.1f}%"
    
    def update_progress(self):
        """Update progress based on current comparisons"""
        from .smart_comparison import SmartComparisonManager
        
        manager = SmartComparisonManager()
        
        # Count direct comparisons
        self.direct_comparisons_made = SmartComparison.objects.filter(
            user=self.user,
            anatomy_type=self.anatomy_type,
            is_inferred=False
        ).count()
        
        # Count inferred comparisons  
        self.inferred_comparisons = SmartComparison.objects.filter(
            user=self.user,
            anatomy_type=self.anatomy_type,
            is_inferred=True
        ).count()
        
        # Get total possible pairs
        available_images = manager._get_available_images(self.anatomy_type)
        self.total_possible_comparisons = len(list(manager._get_all_possible_pairs(available_images)))
        
        # Calculate completion percentage
        total_known = self.direct_comparisons_made + self.inferred_comparisons
        if self.total_possible_comparisons > 0:
            self.completion_percentage = (total_known / self.total_possible_comparisons) * 100
        else:
            self.completion_percentage = 0
        
        self.save()


# ============================================================================
#                         ELO RATING MODELS
# ============================================================================

class EloRatingSession(models.Model):
    """Elo rating session for image folder comparison"""
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    anatomy_type = models.CharField(max_length=10, default='H/J')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    comparison_count = models.IntegerField(default=0)
    is_converged = models.BooleanField(default=False)
    folder_ratings = models.JSONField(default=dict)  # Store ratings for each folder
    
    def save(self, *args, **kwargs):
        # Initialize folder ratings on first save
        if not self.pk and not self.folder_ratings:
            self.initialize_folders()
        super().save(*args, **kwargs)
    
    def initialize_folders(self):
        """Initialize ratings for all available folders"""
        import os
        from django.conf import settings
        from .elorating import create_initial_rating
        
        # Use AEC Rater DB root directory
        aec_root = settings.AEC_RATER_DB_ROOT
        
        if aec_root.exists():
            # Get all subdirectories in AEC Rater DB
            subfolders = [f.name for f in aec_root.iterdir() 
                         if f.is_dir() and not f.name.startswith('.')]
            
            # Initialize ratings for each folder
            self.folder_ratings = {}
            for folder in subfolders:
                self.folder_ratings[folder] = create_initial_rating()
                
        print(f"Initialized {len(self.folder_ratings)} folders: {list(self.folder_ratings.keys())}")
    
    class Meta:
        unique_together = ['user', 'anatomy_type']
    
    def __str__(self):
        return f"EloSession({self.user.username}, {self.anatomy_type}, {self.comparison_count} comps)"
    
    def get_or_create_folder_rating(self, folder_key):
        """Get or create rating for a folder"""
        if folder_key not in self.folder_ratings:
            from .elorating import create_initial_rating
            self.folder_ratings[folder_key] = create_initial_rating()
            self.save()
        return self.folder_ratings[folder_key]
    
    def update_folder_ratings(self, folder1_key, folder2_key, winner):
        """Update ratings based on comparison result"""
        from .elorating import rate_comparison, is_converged
        
        rating1 = self.get_or_create_folder_rating(folder1_key)
        rating2 = self.get_or_create_folder_rating(folder2_key)
        
        updated1, updated2 = rate_comparison(rating1, rating2, winner)
        
        self.folder_ratings[folder1_key] = updated1
        self.folder_ratings[folder2_key] = updated2
        self.comparison_count += 1
        self.is_converged = is_converged(self.folder_ratings)
        self.save()
        
        return updated1, updated2
    
    def get_next_comparison_pair(self):
        """Get the next pair of folders to compare using original elojarjestelma strategy"""
        from .elorating import choose_two_from_folders
        
        if len(self.folder_ratings) < 2:
            return None
        
        try:
            # Use exact same parameters as original elojarjestelma implementation
            return choose_two_from_folders(
                self.folder_ratings, 
                self.comparison_count,
                warmup_random=20,
                exploration_rate=0.30
            )
        except ValueError:
            return None
    
    def get_leaderboard(self):
        """Get current leaderboard"""
        from .elorating import get_leaderboard
        return get_leaderboard(self.folder_ratings)


class EloComparison(models.Model):
    """Individual Elo rating comparison"""
    session = models.ForeignKey(EloRatingSession, on_delete=models.CASCADE, related_name='comparisons')
    folder_1_key = models.CharField(max_length=100)
    folder_2_key = models.CharField(max_length=100)
    winner_key = models.CharField(max_length=100)
    
    # Store ratings before comparison
    folder_1_rating_before = models.FloatField()
    folder_2_rating_before = models.FloatField()
    
    # Store ratings after comparison
    folder_1_rating_after = models.FloatField()
    folder_2_rating_after = models.FloatField()
    
    # Rating changes
    folder_1_change = models.FloatField()
    folder_2_change = models.FloatField()
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"EloComp({self.folder_1_key} vs {self.folder_2_key}, winner: {self.winner_key})"
