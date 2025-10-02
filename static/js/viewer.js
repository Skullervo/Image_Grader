// Medical Image Viewer JavaScript

class MedicalImageViewer {
    constructor() {
        this.currentSession = null;
        this.imagePairs = [];
        this.currentSlice = 0;
        this.windowCenter = 3500;  // Better default for medical images
        this.windowWidth = 3500;   // Better default for medical images
        
        this.initEventListeners();
        
        // Initialize window range display
        setTimeout(() => this.updateWindowRange(), 100);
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
        
        // Windowing controls
        document.getElementById('window-center').addEventListener('input', (e) => {
            this.windowCenter = parseInt(e.target.value);
            document.getElementById('wc-value').textContent = this.windowCenter;
            this.updateWindowRange();
            this.loadImages();
        });
        
        document.getElementById('window-width').addEventListener('input', (e) => {
            this.windowWidth = parseInt(e.target.value);
            document.getElementById('ww-value').textContent = this.windowWidth;
            this.updateWindowRange();
            this.loadImages();
        });
        
        document.getElementById('reset-window').addEventListener('click', () => {
            this.resetWindowing();
        });
        
        document.getElementById('auto-window').addEventListener('click', () => {
            this.autoWindow();
        });
        
        // Windowing presets
        document.querySelectorAll('.preset-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const center = parseInt(btn.dataset.center);
                const width = parseInt(btn.dataset.width);
                this.setWindowing(center, width);
            });
        });
        
        // Mouse tracking for pixel values
        this.setupMouseTracking();
        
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
                case ' ':
                    e.preventDefault();
                    this.loadRandomAnatomy();
                    break;
                case 'r':
                    if (e.ctrlKey) {
                        e.preventDefault();
                        this.resetWindowing();
                    }
                    break;
                case 'a':
                    if (e.ctrlKey) {
                        e.preventDefault();
                        this.autoWindow();
                    }
                    break;
            }
        });
    }
    
    async loadRandomAnatomy() {
        const randomBtn = document.getElementById('random-anatomy-btn');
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
                
                // Auto-window the first image after a short delay
                setTimeout(() => this.autoWindow(), 500);
                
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
        slider.max = this.imagePairs.length - 1;
        slider.value = 0;
        
        document.getElementById('total-slices').textContent = this.imagePairs.length;
    }
    
    setSlice(sliceIndex) {
        if (sliceIndex < 0 || sliceIndex >= this.imagePairs.length) return;
        
        this.currentSlice = sliceIndex;
        
        // Update UI
        document.getElementById('slice-slider').value = sliceIndex;
        document.getElementById('slice-number').textContent = sliceIndex + 1;
        
        // Update navigation buttons
        document.getElementById('first-slice').disabled = sliceIndex === 0;
        document.getElementById('prev-slice').disabled = sliceIndex === 0;
        document.getElementById('next-slice').disabled = sliceIndex === this.imagePairs.length - 1;
        document.getElementById('last-slice').disabled = sliceIndex === this.imagePairs.length - 1;
        
        // Load images
        this.loadImages();
    }
    
    loadImages() {
        if (!this.currentSession || this.imagePairs.length === 0) return;
        
        const currentPair = this.imagePairs[this.currentSlice];
        
        // Update image info panels
        const anatomyName = document.getElementById('anatomy-name').textContent || 'Unknown';
        document.getElementById('image1-info').textContent = `(${currentPair.image_1})`;
        document.getElementById('image2-info').textContent = `(${currentPair.image_2})`;
        
        this.showLoading();
        
        // Load both images with windowing parameters
        const img1 = document.getElementById('image1');
        const img2 = document.getElementById('image2');
        
        const params = `?wc=${this.windowCenter}&ww=${this.windowWidth}`;
        
        img1.src = `/api/session/${this.currentSession}/image/1/${currentPair.image_1}/${params}`;
        img2.src = `/api/session/${this.currentSession}/image/2/${currentPair.image_2}/${params}`;
        
        // Hide loading when both images are loaded
        let loadedCount = 0;
        const onLoad = () => {
            loadedCount++;
            if (loadedCount === 2) {
                this.hideLoading();
            }
        };
        
        img1.onload = () => {
            loadedCount++;
            document.getElementById('placeholder1').style.display = 'none';
            img1.style.display = 'block';
            if (loadedCount === 2) {
                this.hideLoading();
            }
        };
        img2.onload = () => {
            loadedCount++;
            document.getElementById('placeholder2').style.display = 'none';
            img2.style.display = 'block';
            if (loadedCount === 2) {
                this.hideLoading();
            }
        };
        
        img1.onerror = () => {
            console.error('Failed to load image 1');
            this.hideLoading();
        };
        
        img2.onerror = () => {
            console.error('Failed to load image 2');
            this.hideLoading();
        };
    }
    
    resetWindowing() {
        this.windowCenter = 3500;
        this.windowWidth = 3500;
        
        document.getElementById('window-center').value = this.windowCenter;
        document.getElementById('window-width').value = this.windowWidth;
        document.getElementById('wc-value').textContent = this.windowCenter;
        document.getElementById('ww-value').textContent = this.windowWidth;
        
        this.updateWindowRange();
        this.loadImages();
    }
    
    updateWindowRange() {
        const min = Math.round(this.windowCenter - this.windowWidth / 2);
        const max = Math.round(this.windowCenter + this.windowWidth / 2);
        document.getElementById('window-range').textContent = `${min} - ${max}`;
    }
    
    setWindowing(center, width) {
        this.windowCenter = center;
        this.windowWidth = width;
        
        document.getElementById('window-center').value = center;
        document.getElementById('window-width').value = width;
        document.getElementById('wc-value').textContent = center;
        document.getElementById('ww-value').textContent = width;
        
        this.updateWindowRange();
        this.loadImages();
    }
    
    setupMouseTracking() {
        // Add mouse tracking to both images
        const image1 = document.getElementById('image1');
        const image2 = document.getElementById('image2');
        
        if (image1) {
            image1.addEventListener('mousemove', (e) => this.handleMouseMove(e, 1));
            image1.addEventListener('mouseleave', () => this.clearAllPixelValues());
        }
        
        if (image2) {
            image2.addEventListener('mousemove', (e) => this.handleMouseMove(e, 2));
            image2.addEventListener('mouseleave', () => this.clearAllPixelValues());
        }
    }
    
    async handleMouseMove(event, imageNumber) {
        if (!this.currentSession || this.imagePairs.length === 0) return;
        
        const img = event.target;
        const rect = img.getBoundingClientRect();
        
        // Calculate relative position in image
        const x = Math.floor((event.clientX - rect.left) / rect.width * img.naturalWidth);
        const y = Math.floor((event.clientY - rect.top) / rect.height * img.naturalHeight);
        
        try {
            const currentPair = this.imagePairs[this.currentSlice];
            
            // Get pixel values from both images at the same coordinates
            const requests = [
                fetch(`/api/session/${this.currentSession}/pixel/1/${currentPair.image_1}/?x=${x}&y=${y}`),
                fetch(`/api/session/${this.currentSession}/pixel/2/${currentPair.image_2}/?x=${x}&y=${y}`)
            ];
            
            const responses = await Promise.all(requests);
            const data = await Promise.all(responses.map(r => r.json()));
            
            // Update both pixel value displays
            if (!data[0].error) {
                const pixelValueSpan1 = document.getElementById('pixel-value-1');
                if (pixelValueSpan1) {
                    pixelValueSpan1.textContent = `${data[0].pixel_value} (${x},${y})`;
                }
            }
            
            if (!data[1].error) {
                const pixelValueSpan2 = document.getElementById('pixel-value-2');
                if (pixelValueSpan2) {
                    pixelValueSpan2.textContent = `${data[1].pixel_value} (${x},${y})`;
                }
            }
            
        } catch (error) {
            console.error('Error getting pixel values:', error);
            this.clearAllPixelValues();
        }
    }
    
    clearPixelValue(imageNumber) {
        const pixelValueSpan = document.getElementById(`pixel-value-${imageNumber}`);
        if (pixelValueSpan) {
            pixelValueSpan.textContent = '-';
        }
    }
    
    clearAllPixelValues() {
        this.clearPixelValue(1);
        this.clearPixelValue(2);
    }
    
    async autoWindow() {
        if (!this.currentSession || this.imagePairs.length === 0) return;
        
        try {
            const currentPair = this.imagePairs[this.currentSlice];
            const response = await fetch(`/api/session/${this.currentSession}/stats/1/${currentPair.image_1}/`);
            const stats = await response.json();
            
            if (stats.error) {
                console.error('Stats error:', stats.error);
                return;
            }
            
            // Use recommended windowing from image statistics
            this.windowCenter = Math.round(stats.recommended_center);
            this.windowWidth = Math.round(Math.max(stats.recommended_width, 1000)); // Minimum width of 1000
            
            // Fallback if values are still problematic
            if (this.windowWidth <= 0 || isNaN(this.windowWidth)) {
                this.windowWidth = 3500;
            }
            if (this.windowCenter <= 0 || isNaN(this.windowCenter)) {
                this.windowCenter = 3500;
            }
            
            // Update UI controls
            document.getElementById('window-center').value = this.windowCenter;
            document.getElementById('window-width').value = this.windowWidth;
            document.getElementById('wc-value').textContent = this.windowCenter;
            document.getElementById('ww-value').textContent = this.windowWidth;
            
            // Update window range display
            this.updateWindowRange();
            
            // Reload images with new windowing
            this.loadImages();
            
            console.log(`Auto-windowing: Center=${this.windowCenter}, Width=${this.windowWidth}`);
            console.log('Image stats:', stats);
            
        } catch (error) {
            console.error('Auto-windowing failed:', error);
        }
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
    console.log('Ctrl+A : Automaattinen ikkunointi');
    console.log('Välilyönti : Arvo uusi anatomia');
});