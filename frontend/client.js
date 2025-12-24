/**
 * PixelTrace Frontend Client
 * Handles API communication and UI updates
 */

// Configuration
const API_BASE_URL = 'http://localhost:5001/api';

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
const newScanButton = document.getElementById('newScanButton');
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

    // New scan button
    newScanButton.addEventListener('click', resetUI);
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

    // Create image preview URL
    const imagePreviewURL = URL.createObjectURL(selectedFile);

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

        // Display results with image preview
        displayResults(data.results, imagePreviewURL);

    } catch (error) {
        showError(error.message);
        // Clean up preview URL on error
        URL.revokeObjectURL(imagePreviewURL);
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
function displayResults(results, imagePreviewURL) {
    // Clear loading interval
    if (loadingSection.dataset.interval) {
        clearInterval(parseInt(loadingSection.dataset.interval));
    }

    // Show results section
    resultsSection.style.display = 'block';

    // Display uploaded image preview
    if (imagePreviewURL) {
        const uploadedImagePreview = document.getElementById('uploadedImagePreview');
        uploadedImagePreview.src = imagePreviewURL;
    }

    // Display NEW unified verdict (priority display)
    renderVerdict(results.summary);

    // Display overall score and verdict (legacy - kept for backward compat)
    const overallScore = results.summary.overall_score;
    document.getElementById('overallScore').textContent = overallScore.toFixed(3);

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
 * Render Unified Verdict Box (New Risk Engine)
 */
function renderVerdict(summary) {
    // Get or create verdict container
    let verdictContainer = document.getElementById('verdictBox');

    if (!verdictContainer) {
        verdictContainer = document.createElement('div');
        verdictContainer.id = 'verdictBox';

        // Insert at the top of results area
        const resultsArea = document.getElementById('analyzersContainer');
        resultsArea.parentNode.insertBefore(verdictContainer, resultsArea);
    }

    // Extract verdict data
    const riskScore = summary.risk_score || 0;
    const riskVerdict = summary.risk_verdict || 'Unknown';
    const riskColor = summary.risk_color || 'gray';
    const triggers = summary.triggers || [];
    const confidence = summary.confidence || 'N/A';
    const recommendation = summary.recommendation || '';
    const breakdown = summary.breakdown || {};

    // Calculate risk percentage for visual bar
    const riskPercent = Math.min(riskScore, 100);

    // Build verdict HTML
    verdictContainer.innerHTML = `
        <div class="verdict-box verdict-${riskColor}">
            <!-- Header -->
            <div class="verdict-header">
                <div class="verdict-badge">
                    <span class="verdict-icon">${getVerdictIcon(riskColor)}</span>
                    <span class="verdict-label">FORENSIC VERDICT</span>
                </div>
                <div class="verdict-confidence">${confidence}</div>
            </div>

            <!-- Main Verdict Display -->
            <div class="verdict-main">
                <div class="verdict-score-container">
                    <div class="verdict-score-label">Risk Score</div>
                    <div class="verdict-score-value">${riskScore}<span class="score-max">/100</span></div>
                </div>
                <div class="verdict-text-container">
                    <div class="verdict-text">${riskVerdict}</div>
                    <div class="verdict-bar-container">
                        <div class="verdict-bar">
                            <div class="verdict-bar-fill verdict-bar-${riskColor}"
                                 style="width: ${riskPercent}%"></div>
                        </div>
                        <div class="verdict-bar-labels">
                            <span>0</span>
                            <span class="threshold-marker" style="left: 39%">39</span>
                            <span class="threshold-marker" style="left: 79%">79</span>
                            <span>100</span>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Triggers Section -->
            <div class="verdict-triggers">
                <div class="triggers-header">
                    <span class="triggers-icon">⚠</span>
                    Detection Triggers (${triggers.length})
                </div>
                <div class="triggers-list">
                    ${triggers.map(trigger => `
                        <div class="trigger-item">
                            <span class="trigger-bullet">▸</span>
                            <span class="trigger-text">${escapeHtml(trigger)}</span>
                        </div>
                    `).join('')}
                </div>
            </div>

            <!-- Breakdown Section -->
            <div class="verdict-breakdown">
                <div class="breakdown-header">Scoring Breakdown</div>
                <div class="breakdown-grid">
                    <div class="breakdown-item">
                        <div class="breakdown-label">Tier 1: Hard Evidence</div>
                        <div class="breakdown-value">${breakdown.tier1_hard_evidence || 0} pts</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Tier 2: AI Detection</div>
                        <div class="breakdown-value">${breakdown.tier2_ai_detection || 0} pts</div>
                    </div>
                    <div class="breakdown-item">
                        <div class="breakdown-label">Tier 3: Statistical</div>
                        <div class="breakdown-value">${breakdown.tier3_statistical || 0} pts</div>
                    </div>
                </div>
            </div>

            <!-- Recommendation -->
            <div class="verdict-recommendation">
                <div class="recommendation-icon">ℹ</div>
                <div class="recommendation-text">${escapeHtml(recommendation)}</div>
            </div>
        </div>
    `;
}

/**
 * Get verdict icon based on color
 */
function getVerdictIcon(color) {
    switch(color) {
        case 'green': return '✓';
        case 'orange': return '⚠';
        case 'red': return '✗';
        default: return '?';
    }
}

/**
 * Escape HTML to prevent XSS
 */
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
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
    card.className = 'analyzer-card collapsed'; // Start collapsed

    // Score class
    let scoreClass = 'low';
    if (result.score > 0.5) scoreClass = 'high';
    else if (result.score > 0.3) scoreClass = 'medium';

    // Header with expand icon
    const header = `
        <div class="analyzer-header">
            <div class="analyzer-header-left">
                <span class="analyzer-expand-icon">&#x25BC;</span>
                <div class="analyzer-name">${result.module_name}</div>
            </div>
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

    // Wrap content in collapsible container
    const content = `
        <div class="analyzer-content">
            ${interpretationHTML}
            ${detailsHTML}
            ${evidenceHTML}
        </div>
    `;

    card.innerHTML = header + content;

    // Add click handler to toggle collapse
    const headerElement = card.querySelector('.analyzer-header');
    headerElement.addEventListener('click', () => {
        card.classList.toggle('collapsed');
    });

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
