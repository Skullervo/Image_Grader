import random
from pathlib import Path

class ImageRandomizer:
    def __init__(self, base_path):
        
        """
        Initialize with base path to image data
        Expected structure: base_path/VA/{main_category}/{sub_category}/1/ and /2/
        """
        
        self.base_path = Path(base_path)
        self.va_path = self.base_path / 'VA'
    
    def get_available_categories(self):
        
        """Get all available main and sub categories"""
        
        categories = {}
        
        if not self.va_path.exists():
            return categories
        
        # Get main categories (H, K, etc.)
        for main_dir in self.va_path.iterdir():
            if main_dir.is_dir():
                main_category = main_dir.name
                categories[main_category] = []
                
                # Get sub categories (J, R, T, etc.)
                for sub_dir in main_dir.iterdir():
                    if sub_dir.is_dir():
                        sub_category = sub_dir.name
                        
                        # Check if both folders 1 and 2 exist and have files
                        folder_1 = sub_dir / '1'
                        folder_2 = sub_dir / '2'
                        
                        if (folder_1.exists() and folder_2.exists() and 
                            self._has_dicom_files(folder_1) and 
                            self._has_dicom_files(folder_2)):
                            categories[main_category].append(sub_category)
        
        return categories
    
    def _has_dicom_files(self, folder):
        
        """Check if folder contains DICOM files"""
        
        for file in folder.iterdir():
            if file.is_file() and file.suffix.lower() == '.dcm':
                return True
        return False
    
    def create_random_session(self):
        
        """Create a random anatomy session"""
        
        try:
            categories = self.get_available_categories()
            
            if not categories:
                return None
            
            # Randomly select main category
            main_category = random.choice(list(categories.keys()))
            
            if not categories[main_category]:
                return None
            
            # Randomly select sub category
            sub_category = random.choice(categories[main_category])
            
            # Create session info
            anatomy_path = self.va_path / main_category / sub_category
            
            session_info = {
                'main_category': main_category,
                'sub_category': sub_category,
                'anatomy_path': str(anatomy_path),
                'anatomy_name': f"{main_category}/{sub_category}"
            }
            
            return session_info
            
        except Exception as e:
            print(f"Error creating random session: {e}")
            return None
    
    def get_image_pairs(self, session_info):
        
        """Get image pairs from folders 1 and 2"""
        
        try:
            anatomy_path = Path(session_info['anatomy_path'])
            folder_1 = anatomy_path / '1'
            folder_2 = anatomy_path / '2'
            
            # Get DICOM files from both folders
            images_1 = sorted([f.name for f in folder_1.iterdir() 
                             if f.is_file() and f.suffix.lower() == '.dcm'])
            images_2 = sorted([f.name for f in folder_2.iterdir() 
                             if f.is_file() and f.suffix.lower() == '.dcm'])
            
            # Create pairs
            image_pairs = []
            max_images = min(len(images_1), len(images_2))
            
            for i in range(max_images):
                image_pairs.append({
                    'slice_number': i,
                    'image_1': images_1[i],
                    'image_2': images_2[i],
                    'path_1': str(folder_1 / images_1[i]),
                    'path_2': str(folder_2 / images_2[i]),
                    'relative_path_1': f"VA/{session_info['main_category']}/{session_info['sub_category']}/1/{images_1[i]}",
                    'relative_path_2': f"VA/{session_info['main_category']}/{session_info['sub_category']}/2/{images_2[i]}"
                })
            
            return image_pairs
            
        except Exception as e:
            print(f"Error getting image pairs: {e}")
            return []
    
    def get_random_image_pair(self):
        
        """Get a single random image pair"""
        
        session = self.create_random_session()
        if not session:
            return None
        
        image_pairs = self.get_image_pairs(session)
        if not image_pairs:
            return None
        
        # Randomly select one pair from the available pairs
        random_pair = random.choice(image_pairs)
        random_pair['session_info'] = session
        
        return random_pair

# Use case example with AEC Rater DB data
if __name__ == "__main__":
    # Set the path to the DICOM data
    base_path = r"<set_your_initial_path_to_the_folder_here>\AEC Rater DB\AEC Rater DB"
    
    randomizer = ImageRandomizer(base_path)
    
    # Check available categories
    print("Available categories:")
    categories = randomizer.get_available_categories()
    for main_cat, sub_cats in categories.items():
        print(f"  {main_cat}: {sub_cats}")

    # Create random session
    print("\nRandom session:")
    session = randomizer.create_random_session()
    if session:
        print(f"  Anatomy: {session['anatomy_name']}")
        print(f"  Path: {session['anatomy_path']}")
        
        # Get image pairs
        pairs = randomizer.get_image_pairs(session)
        print(f"  Found {len(pairs)} image pairs")
        
        if pairs:
            first_pair = pairs[0]
            print(f"  First pair: {first_pair['image_1']} vs {first_pair['image_2']}")
    else:
        print("  No valid anatomy found")

    # Or get a single random pair directly
    print("\nRandom image pair:")
    random_pair = randomizer.get_random_image_pair()
    if random_pair:
        print(f"  Anatomy: {random_pair['session_info']['anatomy_name']}")
        print(f"  Slice {random_pair['slice_number']}: {random_pair['image_1']} vs {random_pair['image_2']}")
        print(f"  Path 1: {random_pair['path_1']}")
        print(f"  Path 2: {random_pair['path_2']}")