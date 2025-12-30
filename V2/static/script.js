document.addEventListener('DOMContentLoaded', () => {
    const dropZone = document.getElementById('drop-zone');
    const fileInput = document.getElementById('file-input');
    const uploadSection = document.getElementById('upload-section');
    const loadingState = document.getElementById('loading-state');
    const resultsSection = document.getElementById('results-section');
    const resetBtn = document.getElementById('reset-btn');

    // State
    let currentAnalysisId = null;

    // View Toggles
    const viewToggle = document.getElementById('view-toggle');
    const sourceImg = document.getElementById('source-image');
    const elaImg = document.getElementById('ela-image');

    // Feedback Elements
    const feedbackSection = document.getElementById('feedback-section');
    const correctionOptions = document.getElementById('correction-options');

    // ... (rest of simple event listeners) ...

    // Windows global functions for onclick
    window.handleFeedback = function (isCorrect) {
        if (isCorrect) {
            alert("Thanks! The model is reinforced.");
            feedbackSection.classList.add('hidden');
        }
        // If wrong, logic handled by toggleCorrectionOptions
    }

    window.toggleCorrectionOptions = function () {
        correctionOptions.classList.remove('hidden');
    }

    window.sendFeedback = function (actualLabel) {
        if (!currentAnalysisId) return;

        fetch('/feedback', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                id: currentAnalysisId,
                label: actualLabel
            })
        })
            .then(res => res.json())
            .then(data => {
                if (data.success) {
                    alert(`Learning Complete! Loss: ${data.loss.toFixed(4)}\nThe model has updated its weights based on this image.`);
                    feedbackSection.classList.add('hidden');
                    correctionOptions.classList.add('hidden');
                } else {
                    alert("Error: " + data.error);
                }
            })
            .catch(err => {
                console.error(err);
                alert("Failed to send feedback");
            });
    }

    // Browse Link
    document.querySelector('.browse-link').addEventListener('click', () => {
        fileInput.click();
    });

    // File Input Change
    fileInput.addEventListener('change', (e) => {
        if (e.target.files.length > 0) {
            handleFile(e.target.files[0]);
        }
    });

    // Drag & Drop
    ['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, preventDefaults, false);
    });

    function preventDefaults(e) {
        e.preventDefault();
        e.stopPropagation();
    }

    ['dragenter', 'dragover'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.add('drag-over'), false);
    });

    ['dragleave', 'drop'].forEach(eventName => {
        dropZone.addEventListener(eventName, () => dropZone.classList.remove('drag-over'), false);
    });

    dropZone.addEventListener('drop', (e) => {
        const dt = e.dataTransfer;
        const files = dt.files;
        if (files.length > 0) {
            handleFile(files[0]);
        }
    });

    // Upload Handler
    function handleFile(file) {
        if (!file.type.startsWith('image/')) {
            alert('Please upload an image file');
            return;
        }

        // Show loading
        uploadSection.classList.add('hidden');
        loadingState.classList.remove('hidden');
        resultsSection.classList.add('hidden'); // Ensure results hidden on new upload

        const formData = new FormData();
        formData.append('file', file);

        fetch('/analyze', {
            method: 'POST',
            body: formData
        })
            .then(response => response.json())
            .then(data => {
                if (data.error) {
                    alert('Error: ' + data.error);
                    loadingState.classList.add('hidden');
                    uploadSection.classList.remove('hidden');
                    return;
                }
                // Store ID
                currentAnalysisId = data.id;
                showResults(data);
            })
            .catch(err => {
                console.error(err);
                alert('An error occurred during analysis');
                loadingState.classList.add('hidden');
                uploadSection.classList.remove('hidden');
            });
    }

    // Result Display
    function showResults(data) {
        loadingState.classList.add('hidden');
        resultsSection.classList.remove('hidden');

        // Reset Feedback UI
        feedbackSection.classList.remove('hidden');
        correctionOptions.classList.add('hidden');

        // Set Images
        sourceImg.src = data.image_url;
        elaImg.src = data.ela_url;

        // ... (rest of display logic) ...

        // Set Verdict
        const verdictText = document.getElementById('verdict-text');
        verdictText.textContent = data.verdict;
        verdictText.className = 'verdict-text ' + (data.verdict === 'REAL' ? 'verdict-real' : 'verdict-fake');

        // Set Confidence
        document.getElementById('confidence-val').textContent = Math.round(data.confidence) + '%';
        document.getElementById('confidence-fill').style.width = data.confidence + '%';

        // Set Score
        const score = Math.round(data.score);
        document.getElementById('score-text').textContent = score;

        const circle = document.getElementById('score-ring');
        const radius = circle.r.baseVal.value;
        const circumference = radius * 2 * Math.PI;
        const offset = circumference - (score / 100) * circumference;

        circle.style.strokeDashoffset = offset;

        // Default View
        viewToggle.checked = false;
        sourceImg.classList.add('active');
        elaImg.classList.remove('active');
    }

    // View Toggle Logic
    viewToggle.addEventListener('change', (e) => {
        if (e.target.checked) {
            // ELA Mode
            sourceImg.classList.remove('active');
            elaImg.classList.add('active');
        } else {
            // RGB Mode
            elaImg.classList.remove('active');
            sourceImg.classList.add('active');
        }
    });

    // Reset
    resetBtn.addEventListener('click', () => {
        resultsSection.classList.add('hidden');
        uploadSection.classList.remove('hidden');
        fileInput.value = '';
    });
});
