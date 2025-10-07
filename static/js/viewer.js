// Medical Image Viewer JavaScript

class MedicalImageViewer {
    constructor() {
        this.currentSession = null;
        this.imagePairs = [];
        this.currentSlice = 0;
        
        // HU conversion parameters (from global intensity analysis)
        this.huSlope = 0.122074;      // Calculated from 0-32767 → -1000 to +3000 HU
        this.huIntercept = -1000.0;   // Air at -1000 HU
        this.useHUConversion = true;  // Enable HU conversion by default
        
        // Default window/level in HU values optimized for CBCT
        this.windowCenter = this.useHUConversion ? 1000 : 16384;  // 1000 HU (bone range) for CBCT
        this.windowWidth = this.useHUConversion ? 3000 : 8000;     // 3000 HU width for full range visualization
        
        this.initEventListeners();
        
        // Initialize UI controls with correct values
        setTimeout(() => {
            this.initializeSliders();
            this.updateWindowRange();
        }, 100);
    }
    
    // Convert raw pixel value to HU
    pixelToHU(pixelValue) {
        if (!this.useHUConversion) return pixelValue;
        return pixelValue * this.huSlope + this.huIntercept;
    }
    
    // Convert HU back to pixel value
    huToPixel(huValue) {
        if (!this.useHUConversion) return huValue;
        return (huValue - this.huIntercept) / this.huSlope;
    }
    
    // Get display value (assumes backend already returns HU values)
    getDisplayValue(pixelValue) {
        if (this.useHUConversion) {
            return Math.round(pixelValue) + ' HU';  // Ensure integer display
        }
        return Math.round(pixelValue).toString();
    }

    initializeSliders() {
        // Set slider values to match current window settings
        const centerSlider = document.getElementById('window-center');
        const widthSlider = document.getElementById('window-width');
        const centerValue = document.getElementById('wc-value');
        const widthValue = document.getElementById('ww-value');
        
        if (centerSlider) {
            centerSlider.value = this.windowCenter;
            if (centerValue) centerValue.textContent = this.windowCenter;
        }
        
        if (widthSlider) {
            widthSlider.value = this.windowWidth;
            if (widthValue) widthValue.textContent = this.windowWidth;
        }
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
        randomBtn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Randomizing...';
        randomBtn.disabled = true;
        this.showLoading();
        
        try {
            const response = await fetch('/api/random-anatomy/');
            const data = await response.json();
            
            if (data.success) {
                // Create session object with proper structure
                this.currentSession = {
                    id: data.session_id,
                    anatomyName: data.anatomy_name,
                    totalSlices: data.total_slices
                };
                this.imagePairs = data.image_pairs;
                
                console.log('Session loaded:', this.currentSession); // Debug log
                
                // Update UI
                document.getElementById('anatomy-name').textContent = data.anatomy_name;
                document.getElementById('current-anatomy').style.display = 'block';
                
                // Hide comparison warning since anatomy is now loaded
                const comparisonWarning = document.getElementById('comparison-warning');
                if (comparisonWarning) {
                    comparisonWarning.style.display = 'none';
                }
                
                this.setupSliceControls();
                
                // Start from middle slice instead of first
                const middleSlice = Math.floor(this.imagePairs.length / 2);
                this.setSlice(middleSlice);
                
                // Note: Auto-window disabled to use our preset values
                // User can manually click "Auto Window" if needed
                
                // Show controls
                document.getElementById('controls-panel').style.display = 'block';
                document.getElementById('navigation-controls').style.display = 'block';
            } else {
                alert(`Error: ${data.error}`);
            }
            
        } catch (error) {
            console.error('Error loading random anatomy:', error);
            alert(`Error loading anatomy: ${error.message}`);
        } finally {
            randomBtn.innerHTML = '<i class="fas fa-random"></i> Randomize Anatomy';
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
        
        // Get session ID from currentSession object
        const sessionId = this.currentSession && this.currentSession.id ? this.currentSession.id : this.currentSession;
        
        img1.src = `/api/session/${sessionId}/image/1/${currentPair.image_1}/${params}`;
        img2.src = `/api/session/${sessionId}/image/2/${currentPair.image_2}/${params}`;
        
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
        // Reset to appropriate values based on HU conversion setting
        if (this.useHUConversion) {
            this.windowCenter = 1000;  // Bone level (1000 HU)
            this.windowWidth = 3000;   // 3000 HU width
        } else {
            this.windowCenter = 16384; // Middle of 0-32767 range
            this.windowWidth = 8000;   // Reasonable raw width
        }
        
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
        
        if (this.useHUConversion) {
            document.getElementById('window-range').textContent = `${min} - ${max} HU`;
        } else {
            document.getElementById('window-range').textContent = `${min} - ${max} (pixel values)`;
        }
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
            const sessionId = this.currentSession && this.currentSession.id ? this.currentSession.id : this.currentSession;
            const requests = [
                fetch(`/api/session/${sessionId}/pixel/1/${currentPair.image_1}/?x=${x}&y=${y}`),
                fetch(`/api/session/${sessionId}/pixel/2/${currentPair.image_2}/?x=${x}&y=${y}`)
            ];
            
            const responses = await Promise.all(requests);
            const data = await Promise.all(responses.map(r => r.json()));
            
            // Update both pixel value displays with HU conversion
            if (!data[0].error) {
                const pixelValueSpan1 = document.getElementById('pixel-value-1');
                if (pixelValueSpan1) {
                    const displayValue = this.getDisplayValue(data[0].pixel_value);
                    pixelValueSpan1.textContent = `${displayValue} (${x},${y})`;
                }
            }
            
            if (!data[1].error) {
                const pixelValueSpan2 = document.getElementById('pixel-value-2');
                if (pixelValueSpan2) {
                    const displayValue = this.getDisplayValue(data[1].pixel_value);
                    pixelValueSpan2.textContent = `${displayValue} (${x},${y})`;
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
            const sessionId = this.currentSession && this.currentSession.id ? this.currentSession.id : this.currentSession;
            const response = await fetch(`/api/session/${sessionId}/stats/1/${currentPair.image_1}/`);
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

    // Comparison System Methods
    initComparisonMode() {
        this.comparisonMode = false;
        this.comparisonSession = null;
        this.comparisonStats = {
            dataset1Wins: 0,
            dataset2Wins: 0,
            totalComparisons: 0
        };

        // Comparison mode toggle
        const comparisonToggle = document.getElementById('comparison-mode');
        if (comparisonToggle) {
            comparisonToggle.addEventListener('change', (e) => {
                this.toggleComparisonMode(e.target.checked);
            });
        }

        // Comparison choice buttons
        const chooseDataset1 = document.getElementById('choose-dataset1');
        const chooseDataset2 = document.getElementById('choose-dataset2');
        
        if (chooseDataset1) {
            chooseDataset1.addEventListener('click', () => this.submitComparison(1));
        }
        if (chooseDataset2) {
            chooseDataset2.addEventListener('click', () => this.submitComparison(2));
        }

        // Next comparison and finish buttons
        const nextComparison = document.getElementById('next-comparison');
        const finishComparisons = document.getElementById('finish-comparisons');

        if (nextComparison) {
            nextComparison.addEventListener('click', () => this.loadRandomAnatomy());
        }
        if (finishComparisons) {
            finishComparisons.addEventListener('click', () => this.finishComparisons());
        }
    }

    async toggleComparisonMode(enabled) {
        this.comparisonMode = enabled;
        const comparisonControls = document.getElementById('comparison-controls');
        const comparisonStats = document.getElementById('comparison-stats');
        const comparisonWarning = document.getElementById('comparison-warning');

        if (enabled) {
            // Start comparison session
            if (!this.comparisonSession) {
                console.log('Starting new comparison session...');
                await this.startComparisonSession();
                console.log('Comparison session created:', this.comparisonSession);
            }
            comparisonControls.style.display = 'block';
            comparisonStats.style.display = 'block';
            
            // Show/hide warning based on whether anatomy is loaded
            if (comparisonWarning) {
                if (!this.currentSession || !this.currentSession.id) {
                    comparisonWarning.style.display = 'block';
                } else {
                    comparisonWarning.style.display = 'none';
                }
            }
            
            this.updateComparisonStats();
        } else {
            comparisonControls.style.display = 'none';
            comparisonStats.style.display = 'none';
        }
    }

    async startComparisonSession() {
        try {
            console.log('Creating comparison session...');
            // Create a real session on the server
            const response = await fetch('/api/comparison-session/start/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken(),
                },
            });
            
            console.log('Response status:', response.status);
            
            // Handle authentication errors
            if (response.status === 401 || response.status === 403) {
                alert('Sinun täytyy kirjautua sisään aloittaaksesi vertailut. Sinut ohjataan kirjautumissivulle.');
                window.location.href = '/accounts/login/';
                return;
            }
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }
            
            const result = await response.json();
            console.log('Session creation result:', result);
            
            if (result.success) {
                this.comparisonSession = {
                    id: result.session_id,
                    startTime: new Date(),
                    comparisons: []
                };
                console.log('Comparison session started:', this.comparisonSession.id);
            } else {
                throw new Error(result.error || 'Failed to start session');
            }
        } catch (error) {
            console.error('Error starting comparison session:', error);
            
            // Check if it's an authentication error
            if (error.message.includes('authentication') || error.message.includes('login')) {
                alert('Kirjautuminen vaaditaan. Sinut ohjataan kirjautumissivulle.');
                window.location.href = '/accounts/login/';
                return;
            }
            
            alert('Error starting comparison session: ' + error.message);
            // Fallback to local session only if not authentication error
            this.comparisonSession = {
                id: Date.now(),
                startTime: new Date(),
                comparisons: []
            };
            console.log('Using fallback session:', this.comparisonSession.id);
        }
    }

    async submitComparison(winner) {
        console.log('submitComparison called with winner:', winner);
        console.log('currentSession:', this.currentSession);
        console.log('comparisonMode:', this.comparisonMode);
        console.log('comparisonSession:', this.comparisonSession);
        console.log('imagePairs length:', this.imagePairs ? this.imagePairs.length : 'null');
        
        if (!this.comparisonMode) {
            alert('Comparison mode is not active');
            return;
        }
        
        if (!this.currentSession || !this.currentSession.id) {
            alert('No active anatomy session. Please select "Randomize Anatomy" first.');
            return;
        }
        
        if (!this.imagePairs.length || this.currentSlice >= this.imagePairs.length) {
            alert('No available image pairs for comparison');
            return;
        }

        const currentPair = this.imagePairs[this.currentSlice];
        if (!currentPair) {
            alert('Image pairs are not ready for comparison');
            return;
        }
        
        const comparisonData = {
            sessionId: this.currentSession.id,
            anatomyName: this.currentSession.anatomyName,
            sliceNumber: this.currentSlice,
            image1Path: currentPair.path_1,
            image2Path: currentPair.path_2,
            winner: winner,
            timestamp: new Date()
        };

        try {
            // Save comparison to server
            const response = await fetch('/api/submit-comparison/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': this.getCsrfToken()
                },
                body: JSON.stringify({
                    comparison_session_id: this.comparisonSession ? this.comparisonSession.id : null,
                    anatomy_session_id: this.currentSession.id,
                    slice_number: this.currentSlice,
                    image_1_path: currentPair.path_1,
                    image_2_path: currentPair.path_2,
                    winner: winner
                })
            });
            
            // Handle authentication errors
            if (response.status === 401 || response.status === 403) {
                alert('Sinun täytyy kirjautua sisään tallentaaksesi vertailuja. Sinut ohjataan kirjautumissivulle.');
                window.location.href = '/accounts/login/';
                return;
            }
            
            console.log('Sent comparison_session_id:', this.comparisonSession ? this.comparisonSession.id : null);

            const result = await response.json();
            
            if (result.success) {
                // Update session ID if it was created on server
                if (!this.comparisonSession || !this.comparisonSession.id) {
                    this.comparisonSession = {
                        id: result.comparison_session_id,
                        startTime: new Date(),
                        comparisons: []
                    };
                }
                
                // Update local stats
                this.comparisonSession.comparisons.push(comparisonData);
                if (winner === 1) {
                    this.comparisonStats.dataset1Wins++;
                } else {
                    this.comparisonStats.dataset2Wins++;
                }
                this.comparisonStats.totalComparisons++;
                
                this.updateComparisonStats();
                
                // Show success message
                const winnerName = winner === 1 ? 'Datasetti 1' : 'Datasetti 2';
                this.showTemporaryMessage(`✓ Valinta tallennettu: ${winnerName}`, 'success');
                
            } else {
                throw new Error(result.error || 'Virhe tallentaessa vertailua');
            }
        } catch (error) {
            console.error('Error submitting comparison:', error);
            
            // Check if it's an authentication error
            if (error.message.includes('authentication') || error.message.includes('login')) {
                alert('Kirjautuminen vaaditaan. Sinut ohjataan kirjautumissivulle.');
                window.location.href = '/accounts/login/';
            } else {
                alert('Virhe tallentaessa vertailua: ' + error.message);
            }
        }
    }

    updateComparisonStats() {
        document.getElementById('dataset1-wins').textContent = this.comparisonStats.dataset1Wins;
        document.getElementById('dataset2-wins').textContent = this.comparisonStats.dataset2Wins;
        document.getElementById('total-comparisons').textContent = this.comparisonStats.totalComparisons;
    }

    async finishComparisons() {
        if (!this.comparisonSession || this.comparisonStats.totalComparisons === 0) {
            alert('No comparisons to finish');
            return;
        }

        const confirmed = confirm(
            `Haluatko lopettaa vertailut?\n\n` +
            `Vertailuja yhteensä: ${this.comparisonStats.totalComparisons}\n` +
            `Datasetti 1 voitot: ${this.comparisonStats.dataset1Wins}\n` +
            `Datasetti 2 voitot: ${this.comparisonStats.dataset2Wins}`
        );

        if (confirmed) {
            try {
                // Finish session on server
                const response = await fetch('/api/finish-session/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': this.getCsrfToken()
                    },
                    body: JSON.stringify({
                        comparison_session_id: this.comparisonSession.id
                    })
                });

                const result = await response.json();
                
                if (result.success) {
                    this.showComparisonResults(result.statistics);
                    this.resetComparison();
                } else {
                    throw new Error(result.error || 'Virhe lopettaessa sessiota');
                }
            } catch (error) {
                console.error('Error finishing session:', error);
                alert('Error finishing session: ' + error.message);
            }
        }
    }

    showComparisonResults(stats) {
        const winner = stats.dataset_1_wins > stats.dataset_2_wins ? 'Dataset 1' : 
                      stats.dataset_2_wins > stats.dataset_1_wins ? 'Dataset 2' : 'Tie';
        
        alert(
            `Comparison session completed!\n\n` +
            `Total comparisons: ${stats.total_comparisons}\n` +
            `Dataset 1: ${stats.dataset_1_wins} wins (${stats.dataset_1_percentage.toFixed(1)}%)\n` +
            `Dataset 2: ${stats.dataset_2_wins} wins (${stats.dataset_2_percentage.toFixed(1)}%)\n\n` +
            `Winner: ${winner}`
        );
    }

    resetComparison() {
        this.comparisonMode = false;
        this.comparisonSession = null;
        this.comparisonStats = {
            dataset1Wins: 0,
            dataset2Wins: 0,
            totalComparisons: 0
        };

        // Reset UI
        document.getElementById('comparison-mode').checked = false;
        document.getElementById('comparison-controls').style.display = 'none';
        document.getElementById('comparison-stats').style.display = 'none';
        this.updateComparisonStats();
    }

    showTemporaryMessage(message, type = 'info') {
        // Create temporary message element
        const messageEl = document.createElement('div');
        messageEl.className = `alert alert-${type} alert-dismissible fade show position-fixed`;
        messageEl.style.cssText = 'top: 20px; right: 20px; z-index: 9999; min-width: 300px;';
        messageEl.innerHTML = `
            ${message}
            <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
        `;
        
        document.body.appendChild(messageEl);
        
        // Auto-remove after 3 seconds
        setTimeout(() => {
            if (messageEl.parentNode) {
                messageEl.remove();
            }
        }, 3000);
    }

    getCsrfToken() {
        const token = document.querySelector('[name=csrfmiddlewaretoken]');
        return token ? token.value : '';
    }
}

// Initialize viewer when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const viewer = new MedicalImageViewer();
    
    // Initialize comparison mode
    viewer.initComparisonMode();
    
    // Show keyboard shortcuts info
    console.log('Medical Image Viewer - Näppäinkomennot:');
    console.log('← / → : Edellinen/Seuraava leike');
    console.log('Home/End : Ensimmäinen/Viimeinen leike');
    console.log('Ctrl+R : Nollaa ikkunointi');
    console.log('Ctrl+A : Automaattinen ikkunointi');
    console.log('Välilyönti : Arvo uusi anatomia');
    console.log('Vertailutila: Valitse parempi kuva ja tallenna tulos');
});