// Medical Image Viewer JavaScript

class MedicalImageViewer {
    constructor() {
        this.currentSession = null;
        this.imagePairs = [];
        this.currentSlice = 0;
        this.windowCenter = 3500;  // Better default for medical images
        this.windowWidth = 3500;   // Better default for medical images
        
        this.initEventListeners();
    }
    
    initEventListeners() {
        // Random anatomy button
        const randomBtn = document.getElementById('random-anatomy-btn');
        if (randomBtn) {
            randomBtn.addEventListener('click', () => {
                this.loadRandomAnatomy();
            });
        }
        
        // Slice navigation
        document.getElementById('slice-slider').addEventListener('input', (e) => {
            this.setSlice(parseInt(e.target.value));
        });
        
        document.getElementById('first-slice').addEventListener('click', () => {
            this.setSlice(0);
        });
        
        document.getElementById('prev-slice').addEventListener('click', () => {
            this.setSlice(Math.max(0, this.currentSlice - 1));
        });
        
        document.getElementById('next-slice').addEventListener('click', () => {
            this.setSlice(Math.min(this.imagePairs.length - 1, this.currentSlice + 1));
        });
        
        document.getElementById('last-slice').addEventListener('click', () => {
            this.setSlice(this.imagePairs.length - 1);
        });
        
        // Window/Level controls
        document.getElementById('window-center').addEventListener('input', (e) => {
            this.windowCenter = parseInt(e.target.value);
            document.getElementById('wc-value').textContent = this.windowCenter;
            this.updateImages();
        });
        
        document.getElementById('window-width').addEventListener('input', (e) => {
            this.windowWidth = parseInt(e.target.value);
            document.getElementById('ww-value').textContent = this.windowWidth;
            this.updateImages();
        });
        
        document.getElementById('reset-window').addEventListener('click', () => {
            this.resetWindowing();
        });
        
        // Keyboard shortcuts
        document.addEventListener('keydown', (e) => {
            if (!this.currentSession) return;
            
            switch(e.key) {
                case 'ArrowLeft':
                    e.preventDefault();
                    this.setSlice(Math.max(0, this.currentSlice - 1));
                    break;
                case 'ArrowRight':
                    e.preventDefault();
                    this.setSlice(Math.min(this.imagePairs.length - 1, this.currentSlice + 1));
                    break;
                case 'Home':
                    e.preventDefault();
                    this.setSlice(0);
                    break;
                case 'End':
                    e.preventDefault();
                    this.setSlice(this.imagePairs.length - 1);
                    break;
                case 'r':
                    if (e.ctrlKey) {
                        e.preventDefault();
                        this.resetWindowing();
                    }
                    break;
                case ' ':
                    e.preventDefault();
                    this.loadRandomAnatomy();
                    break;
            }
        });
    }
    
    async loadRandomAnatomy() {
        const randomBtn = document.getElementById('random-anatomy-btn');
        
        // Show loading
        randomBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Arpoo...';
        randomBtn.disabled = true;
        this.showLoading();
        
        try {
            const response = await fetch('/api/random-anatomy/');
            const data = await response.json();
            
            if (data.success) {
                this.currentSession = data.session_id;
                this.imagePairs = data.image_pairs;
                
                // Update UI
                document.getElementById('anatomy-name').textContent = data.anatomy_name;
                document.getElementById('current-anatomy').style.display = 'block';
                
                this.setupSliceControls();
                this.setSlice(0);
                
                // Show controls
                document.getElementById('controls-panel').style.display = 'block';
                document.getElementById('navigation-controls').style.display = 'block';
            } else {
                alert(`Virhe: ${data.error}`);
            }
            
        } catch (error) {
            console.error('Error loading random anatomy:', error);
            alert(`Virhe ladattaessa anatomiaa: ${error.message}`);
        } finally {
            randomBtn.innerHTML = '<i class="fas fa-random"></i> Arvo Anatomia';
            randomBtn.disabled = false;
            this.hideLoading();
        }
    }
    
    setupSliceControls() {
        const slider = document.getElementById('slice-slider');
        const totalSlices = document.getElementById('total-slices');
        
        slider.max = this.imagePairs.length - 1;
        slider.value = 0;
        totalSlices.textContent = this.imagePairs.length;
    }
    
    setSlice(sliceIndex) {
        if (sliceIndex < 0 || sliceIndex >= this.imagePairs.length) return;
        
        this.currentSlice = sliceIndex;
        
        // Update UI
        document.getElementById('slice-slider').value = sliceIndex;
        document.getElementById('slice-number').textContent = sliceIndex + 1;
        
        // Update image info with full path
        const pair = this.imagePairs[sliceIndex];
        
        document.getElementById('image1-info').textContent = `(${pair.image_1} - ${pair.path_1})`;
        document.getElementById('image2-info').textContent = `(${pair.image_2} - ${pair.path_2})`;
        
        this.updateImages();
    }
    
    updateImages() {
        if (!this.currentSession || this.currentSlice >= this.imagePairs.length) return;
        
        const pair = this.imagePairs[this.currentSlice];
        const params = new URLSearchParams({
            wc: this.windowCenter,
            ww: this.windowWidth
        });
        
        const image1Url = `/api/session/${this.currentSession}/image/1/${pair.image_1}/?${params}`;
        const image2Url = `/api/session/${this.currentSession}/image/2/${pair.image_2}/?${params}`;
        
        this.loadImage('image1', image1Url, 'placeholder1');
        this.loadImage('image2', image2Url, 'placeholder2');
    }
    
    loadImage(imageId, url, placeholderId) {
        const img = document.getElementById(imageId);
        const placeholder = document.getElementById(placeholderId);
        
        img.style.display = 'none';
        placeholder.style.display = 'block';
        
        // Add loading class to container
        img.parentElement.classList.add('loading');
        
        img.onload = () => {
            img.style.display = 'block';
            placeholder.style.display = 'none';
            img.parentElement.classList.remove('loading');
        };
        
        img.onerror = () => {
            console.error(`Failed to load image: ${url}`);
            img.parentElement.classList.remove('loading');
        };
        
        img.src = url;
    }
    
    resetWindowing() {
        this.windowCenter = 0;
        this.windowWidth = 255;
        
        document.getElementById('window-center').value = this.windowCenter;
        document.getElementById('window-width').value = this.windowWidth;
        document.getElementById('wc-value').textContent = this.windowCenter;
        document.getElementById('ww-value').textContent = this.windowWidth;
        
        this.updateImages();
    }
    
    showLoading() {
        document.getElementById('image1').parentElement.classList.add('loading');
        document.getElementById('image2').parentElement.classList.add('loading');
    }
    
    hideLoading() {
        document.getElementById('image1').parentElement.classList.remove('loading');
        document.getElementById('image2').parentElement.classList.remove('loading');
    }
}

// Initialize viewer when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const viewer = new MedicalImageViewer();
    
    // Show keyboard shortcuts info
    console.log('Medical Image Viewer - Näppäinkomennot:');
    console.log('← / → : Edellinen/Seuraava leike');
    console.log('Home/End : Ensimmäinen/Viimeinen leike');
    console.log('Ctrl+R : Nollaa ikkunointi');
    console.log('Välilyönti : Arvo uusi anatomia');
});