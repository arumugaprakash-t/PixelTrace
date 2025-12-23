/**
 * PixelTrace Frontend Client
 * Handles API communication and UI updates
 */

// Configuration
const API_BASE_URL = 'http://localhost:5000/api';

// State
let selectedFile = null;

// DOM Elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const fileInfo = document.getElementById('fileInfo');
const fileName = document.getElementById('fileName');
const fileSize = document.getElementById('fileSize');
const scanButton = document.getElementById('scanButton');
const loadingSection = document.getElementById('loadingSection');
const loadingSubtext = document.getElementById('loadingSubtext');
const resultsSection = document.getElementById('resultsSection');
const errorSection = document.getElementById('errorSection');
const errorMessage = document.getElementById('errorMessage');
const retryButton = document.getElementById('retryButton');
const statusDot = document.getElementById('statusDot');
const apiStatus = document.getElementById('apiStatus');

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initializeEventListeners();
    checkAPIHealth();
});

/**
 * Initialize all event listeners
 */
function initializeEventListeners() {
    // Upload area click
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });

    // File input change
    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);

    // Scan button
    scanButton.addEventListener('click', handleScan);

    // Retry button
    retryButton.addEventListener('click', resetUI);
}

/**
 * Check API server health
 */
async function checkAPIHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        const data = await response.json();

        if (data.status === 'online') {
            statusDot.classList.add('online');
            apiStatus.textContent = 'API Online';
        } else {
            throw new Error('API offline');
        }
    } catch (error) {
        statusDot.classList.add('offline');
        apiStatus.textContent = 'API Offline';
        console.error('API health check failed:', error);
    }
}

/**
 * Handle drag over event
 */
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

/**
 * Handle drag leave event
 */
function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

/**
 * Handle file drop
 */
function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

/**
 * Handle file selection from input
 */
function handleFileSelect(e) {
    const files = e.target.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

/**
 * Process selected file
 */
function handleFile(file) {
    // Validate file type
    const validTypes = ['image/jpeg', 'image/png', 'image/bmp', 'image/tiff', 'image/webp'];
    if (!validTypes.includes(file.type)) {
        showError('Invalid file type. Please select an image file.');
        return;
    }

    // Validate file size (50MB max)
    const maxSize = 50 * 1024 * 1024;
    if (file.size > maxSize) {
        showError('File too large. Maximum size is 50MB.');
        return;
    }

    selectedFile = file;

    // Display file info
    fileName.textContent = file.name;
    fileSize.textContent = formatFileSize(file.size);

    uploadArea.style.display = 'none';
    fileInfo.style.display = 'block';
}

/**
 * Format file size in human-readable format
 */
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';

    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));

    return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

/**
 * Handle scan button click
 */
async function handleScan() {
    if (!selectedFile) return;

    // Hide file info, show loading
    fileInfo.style.display = 'none';
    loadingSection.style.display = 'block';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';

    // Animate loading text
    animateLoadingText();

    try {
        // Prepare form data
        const formData = new FormData();
        formData.append('image', selectedFile);

        // Send to API
        const response = await fetch(`${API_BASE_URL}/scan`, {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.message || 'Scan failed');
        }

        // Display results
        displayResults(data.results);

    } catch (error) {
        showError(error.message);
    } finally {
        loadingSection.style.display = 'none';
    }
}

/**
 * Animate loading text
 */
function animateLoadingText() {
    const messages = [
        'Analyzing pixel patterns...',
        'Detecting compression artifacts...',
        'Extracting metadata...',
        'Running forensic modules...',
        'Calculating scores...'
    ];

    let index = 0;
    const interval = setInterval(() => {
        loadingSubtext.textContent = messages[index];
        index = (index + 1) % messages.length;
    }, 1500);

    // Store interval ID to clear it later
    loadingSection.dataset.interval = interval;
}

/**
 * Display analysis results
 */
function displayResults(results) {
    // Clear loading interval
    if (loadingSection.dataset.interval) {
        clearInterval(parseInt(loadingSection.dataset.interval));
    }

    // Show results section
    resultsSection.style.display = 'block';

    // Display overall score and verdict
    const overallScore = results.summary.overall_score;
    document.getElementById('overallScore').textContent = overallScore.toFixed(3);
    document.getElementById('scoreFill').style.width = (overallScore * 100) + '%';

    const verdictElement = document.getElementById('verdict');
    verdictElement.textContent = results.summary.verdict;

    // Set verdict color based on score
    verdictElement.className = 'verdict-value';
    if (overallScore < 0.3) {
        verdictElement.classList.add('authentic');
    } else if (overallScore < 0.6) {
        verdictElement.classList.add('suspicious');
    } else {
        verdictElement.classList.add('manipulated');
    }

    // Display image info
    displayImageInfo(results.image_info);

    // Display analyzer results
    displayAnalyzerResults(results.analyzer_results);
}

/**
 * Display image information
 */
function displayImageInfo(imageInfo) {
    const imageInfoPanel = document.getElementById('imageInfo');
    imageInfoPanel.innerHTML = '';

    const infoItems = [
        { key: 'Filename', value: imageInfo.filename },
        { key: 'Format', value: imageInfo.format },
        { key: 'Dimensions', value: `${imageInfo.width} × ${imageInfo.height}` },
        { key: 'Mode', value: imageInfo.mode },
        { key: 'File Size', value: formatFileSize(imageInfo.file_size_bytes) },
        { key: 'Has EXIF', value: imageInfo.has_exif ? 'Yes' : 'No' }
    ];

    infoItems.forEach(item => {
        const itemDiv = document.createElement('div');
        itemDiv.className = 'info-item';
        itemDiv.innerHTML = `
            <span class="info-key">${item.key}:</span>
            <span class="info-value">${item.value}</span>
        `;
        imageInfoPanel.appendChild(itemDiv);
    });
}

/**
 * Display individual analyzer results
 */
function displayAnalyzerResults(analyzerResults) {
    const container = document.getElementById('analyzersContainer');
    container.innerHTML = '';

    analyzerResults.forEach(result => {
        if (result.error) {
            // Skip failed analyzers
            return;
        }

        const card = createAnalyzerCard(result);
        container.appendChild(card);
    });
}

/**
 * Create analyzer result card
 */
function createAnalyzerCard(result) {
    const card = document.createElement('div');
    card.className = 'analyzer-card';

    // Score class
    let scoreClass = 'low';
    if (result.score > 0.5) scoreClass = 'high';
    else if (result.score > 0.3) scoreClass = 'medium';

    // Header
    const header = `
        <div class="analyzer-header">
            <div class="analyzer-name">${result.module_name}</div>
            <div class="analyzer-score ${scoreClass}">${result.score.toFixed(3)}</div>
        </div>
    `;

    // Details
    let detailsHTML = '<div class="analyzer-details">';
    if (result.details) {
        for (const [key, value] of Object.entries(result.details)) {
            if (key === 'interpretation') continue; // Handle separately

            // Format the key
            const formattedKey = key.replace(/_/g, ' ')
                .replace(/\b\w/g, l => l.toUpperCase());

            // Format the value
            let formattedValue = value;
            if (typeof value === 'object' && value !== null) {
                formattedValue = JSON.stringify(value, null, 2);
            } else if (typeof value === 'number') {
                formattedValue = value.toFixed(3);
            } else if (typeof value === 'boolean') {
                formattedValue = value ? 'Yes' : 'No';
            }

            detailsHTML += `
                <div class="detail-row">
                    <span class="detail-key">${formattedKey}:</span>
                    <span class="detail-value">${formattedValue}</span>
                </div>
            `;
        }
    }
    detailsHTML += '</div>';

    // Interpretation
    let interpretationHTML = '';
    if (result.details && result.details.interpretation) {
        interpretationHTML = `
            <div class="analyzer-interpretation">
                ${result.details.interpretation}
            </div>
        `;
    }

    // Evidence image
    let evidenceHTML = '';
    if (result.evidence_url) {
        evidenceHTML = `
            <div>
                <span class="evidence-label">&#x1F50E; Forensic Evidence:</span>
                <img src="${API_BASE_URL}${result.evidence_url}"
                     alt="Evidence from ${result.module_name}"
                     class="evidence-image"
                     loading="lazy">
            </div>
        `;
    }

    card.innerHTML = header + interpretationHTML + detailsHTML + evidenceHTML;

    return card;
}

/**
 * Show error message
 */
function showError(message) {
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    fileInfo.style.display = 'none';
    errorSection.style.display = 'block';

    errorMessage.textContent = message;
}

/**
 * Reset UI to initial state
 */
function resetUI() {
    selectedFile = null;

    uploadArea.style.display = 'block';
    fileInfo.style.display = 'none';
    loadingSection.style.display = 'none';
    resultsSection.style.display = 'none';
    errorSection.style.display = 'none';

    fileInput.value = '';

    // Re-check API health
    checkAPIHealth();
}
