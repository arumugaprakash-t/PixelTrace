"""
PixelTrace V3 - Simple Forensic Analysis API

Focused on practical forgery detection with 3 core analyzers:
- ELA (Enhanced multi-quality)
- Clone Detection
- Noise Analysis
"""

import os
import uuid
import tempfile
import atexit
import glob
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from analyzers.ela_analyzer import ELAAnalyzer
from analyzers.clone_analyzer import CloneAnalyzer
from analyzers.noise_analyzer import NoiseAnalyzer


app = Flask(__name__)
CORS(app)

# Configuration
EVIDENCE_FOLDER = 'static/evidence'
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'bmp'}
MAX_FILE_SIZE = 20 * 1024 * 1024  # 20MB
EVIDENCE_RETENTION_HOURS = 1  # Auto-delete evidence files older than 1 hour

app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure directories exist
os.makedirs(EVIDENCE_FOLDER, exist_ok=True)

# Cleanup old evidence files on startup
def cleanup_old_evidence():
    """Remove evidence files older than EVIDENCE_RETENTION_HOURS."""
    try:
        cutoff_time = datetime.now() - timedelta(hours=EVIDENCE_RETENTION_HOURS)
        evidence_files = glob.glob(os.path.join(EVIDENCE_FOLDER, '*'))

        for filepath in evidence_files:
            if os.path.isfile(filepath):
                file_time = datetime.fromtimestamp(os.path.getmtime(filepath))
                if file_time < cutoff_time:
                    os.remove(filepath)
                    print(f"Cleaned up old evidence: {os.path.basename(filepath)}")
    except Exception as e:
        print(f"Evidence cleanup error: {e}")

# Run cleanup on startup
cleanup_old_evidence()

# Schedule cleanup on shutdown
atexit.register(cleanup_old_evidence)

# Initialize analyzers
analyzers = {
    'ela': ELAAnalyzer(qualities=[90, 95, 85], scale=15),
    'clone': CloneAnalyzer(nfeatures=2000, ratio_threshold=0.75, min_distance=30),
    'noise': NoiseAnalyzer(window_size=25, threshold_factor=2.0)
}


def allowed_file(filename):
    """Check if file extension is allowed."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def calculate_verdict(results):
    """
    Calculate simple verdict based on analyzer results.

    Returns: (verdict, color, overall_score, summary)
    """
    scores = [r['score'] for r in results if r['score'] is not None]

    if not scores:
        return 'Error', 'gray', 0.0, 'Analysis failed'

    # Weighted scoring (Clone detection has highest weight)
    ela_score = results[0]['score']
    clone_score = results[1]['score']
    noise_score = results[2]['score']

    # Clone detection is critical evidence (highest weight)
    overall_score = (
        0.3 * ela_score +
        0.5 * clone_score +  # Clone is smoking gun
        0.2 * noise_score
    )

    # Determine verdict
    if clone_score > 0.8 or overall_score > 0.7:
        verdict = 'TAMPERED'
        color = 'red'
        summary = 'Strong evidence of image manipulation detected'
    elif overall_score > 0.4:
        verdict = 'SUSPICIOUS'
        color = 'orange'
        summary = 'Multiple suspicious indicators found'
    else:
        verdict = 'AUTHENTIC'
        color = 'green'
        summary = 'No significant tampering indicators detected'

    return verdict, color, round(overall_score, 2), summary


@app.route('/api/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'online',
        'service': 'PixelTrace V3',
        'version': '3.0',
        'analyzers': list(analyzers.keys())
    })


@app.route('/api/analyze', methods=['POST'])
def analyze():
    """
    Analyze uploaded image with all 3 analyzers.

    Expects: multipart/form-data with 'image' field
    Returns: JSON with analysis results and verdict
    """
    # Validate file upload
    if 'image' not in request.files:
        return jsonify({'error': 'No image provided'}), 400

    file = request.files['image']

    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename):
        return jsonify({
            'error': 'Invalid file type',
            'allowed': list(ALLOWED_EXTENSIONS)
        }), 400

    # Use temporary file that auto-deletes
    temp_file = None

    try:
        # Create temporary file (auto-deleted after use)
        # NOTE: We never save to permanent uploads folder - privacy first!
        file_extension = file.filename.rsplit('.', 1)[1].lower()

        with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{file_extension}') as temp_file:
            file.save(temp_file.name)
            temp_path = temp_file.name

        # Run all analyzers
        results = []

        for analyzer_name, analyzer in analyzers.items():
            print(f"Running {analyzer_name} analyzer...")
            result = analyzer.analyze(temp_path, EVIDENCE_FOLDER)

            # Convert evidence path to URL
            if result.get('evidence'):
                evidence_filename = os.path.basename(result['evidence'])
                result['evidence_url'] = f"/evidence/{evidence_filename}"  # No /api prefix - frontend adds it

            results.append({
                'analyzer': analyzer_name.upper(),
                'score': result['score'],
                'confidence': result['confidence'],
                'evidence_url': result.get('evidence_url'),
                'details': result['details']
            })

        # Calculate overall verdict
        verdict, color, overall_score, summary = calculate_verdict(results)

        # Clean up temporary file immediately
        if os.path.exists(temp_path):
            os.remove(temp_path)
            print(f"Deleted temporary upload: {os.path.basename(temp_path)}")

        # Run periodic cleanup of old evidence
        cleanup_old_evidence()

        return jsonify({
            'success': True,
            'verdict': {
                'result': verdict,
                'color': color,
                'score': overall_score,
                'summary': summary
            },
            'analysis': results
        })

    except Exception as e:
        # Clean up temp file on error
        if temp_file and os.path.exists(temp_file.name):
            os.remove(temp_file.name)

        return jsonify({
            'error': 'Analysis failed',
            'message': str(e)
        }), 500


@app.route('/api/evidence/<filename>', methods=['GET'])
def serve_evidence(filename):
    """Serve evidence images."""
    try:
        return send_from_directory(EVIDENCE_FOLDER, filename)
    except FileNotFoundError:
        return jsonify({'error': 'Evidence file not found'}), 404


@app.errorhandler(413)
def file_too_large(e):
    """Handle file too large errors."""
    return jsonify({
        'error': 'File too large',
        'max_size_mb': MAX_FILE_SIZE / (1024 * 1024)
    }), 413


if __name__ == '__main__':
    # Use port 5001 to avoid conflict with macOS AirPlay Receiver on 5000
    PORT = 5001

    print("=" * 60)
    print("PixelTrace V3 - Forensic Analysis API")
    print("=" * 60)
    print("Analyzers: ELA, Clone Detection, Noise Analysis")
    print(f"Running on http://localhost:{PORT}")
    print("=" * 60)

    app.run(debug=True, host='0.0.0.0', port=PORT)
