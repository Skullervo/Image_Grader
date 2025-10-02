from django.db import models
import os
import random
from pathlib import Path
from django.conf import settings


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
        import random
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
