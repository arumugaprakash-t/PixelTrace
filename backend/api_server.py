"""
PixelTrace REST API Server

Flask-based REST API that exposes forensic analysis capabilities
as JSON endpoints for frontend consumption.
"""

import os
import uuid
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from werkzeug.utils import secure_filename

from pixel_trace_engine import PixelTraceEngine
from utils.image_loader import ImageLoader, ImageLoadError


# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for all routes

# Configuration
UPLOAD_FOLDER = './uploads'
STATIC_REPORTS_FOLDER = './static_reports'
ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'bmp', 'tiff', 'tif', 'webp'}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50 MB

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['STATIC_REPORTS_FOLDER'] = STATIC_REPORTS_FOLDER
app.config['MAX_CONTENT_LENGTH'] = MAX_FILE_SIZE

# Ensure required folders exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(STATIC_REPORTS_FOLDER, exist_ok=True)


def allowed_file(filename: str) -> bool:
    """
    Check if the uploaded file has an allowed extension.

    Args:
        filename: The name of the uploaded file

    Returns:
        True if extension is allowed, False otherwise
    """
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


@app.route('/api/health', methods=['GET'])
def health_check():
    """
    Health check endpoint.

    Returns:
        JSON response indicating server status
    """
    return jsonify({
        'status': 'online',
        'service': 'PixelTrace API',
        'version': '1.0'
    })


@app.route('/api/analyzers', methods=['GET'])
def list_analyzers():
    """
    List all available analyzer modules.

    Returns:
        JSON response with list of registered analyzers
    """
    engine = PixelTraceEngine()
    analyzers = engine.list_analyzers()

    return jsonify({
        'analyzers': analyzers,
        'total': len(analyzers)
    })


@app.route('/api/scan', methods=['POST'])
def scan_image():
    """
    Perform forensic scan on uploaded image.

    Expected:
        - Form data with 'image' file field

    Returns:
        JSON response containing scan results
    """
    # Check if file is present in request
    if 'image' not in request.files:
        return jsonify({
            'error': 'No file provided',
            'message': 'Please upload an image file'
        }), 400

    file = request.files['image']

    # Check if filename is empty
    if file.filename == '':
        return jsonify({
            'error': 'Empty filename',
            'message': 'No file selected'
        }), 400

    # Validate file extension
    if not allowed_file(file.filename):
        return jsonify({
            'error': 'Invalid file type',
            'message': f'Allowed types: {", ".join(ALLOWED_EXTENSIONS)}'
        }), 400

    try:
        # Generate unique filename to avoid collisions
        original_filename = secure_filename(file.filename)
        file_extension = Path(original_filename).suffix
        unique_filename = f"{uuid.uuid4().hex}{file_extension}"
        upload_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)

        # Save uploaded file
        file.save(upload_path)

        # Initialize forensic engine
        engine = PixelTraceEngine()

        # Run forensic scan
        results = engine.run_full_scan(
            image_path=upload_path,
            output_folder=app.config['STATIC_REPORTS_FOLDER']
        )

        # Convert evidence paths to API URLs
        for result in results.get('analyzer_results', []):
            if result.get('evidence_path'):
                evidence_filename = Path(result['evidence_path']).name
                result['evidence_url'] = f"/api/reports/{evidence_filename}"

        # Clean up uploaded file after processing
        if os.path.exists(upload_path):
            os.remove(upload_path)

        return jsonify({
            'success': True,
            'results': results
        }), 200

    except ImageLoadError as e:
        # Clean up uploaded file on error
        if os.path.exists(upload_path):
            os.remove(upload_path)

        return jsonify({
            'error': 'Image validation failed',
            'message': str(e)
        }), 400

    except Exception as e:
        # Clean up uploaded file on error
        if 'upload_path' in locals() and os.path.exists(upload_path):
            os.remove(upload_path)

        return jsonify({
            'error': 'Processing failed',
            'message': str(e)
        }), 500


@app.route('/api/reports/<filename>', methods=['GET'])
def serve_report(filename):
    """
    Serve generated forensic evidence files (like ELA heatmaps).

    Args:
        filename: Name of the report file to serve

    Returns:
        The requested file or 404 error
    """
    try:
        # Sanitize filename to prevent directory traversal
        safe_filename = secure_filename(filename)

        return send_from_directory(
            app.config['STATIC_REPORTS_FOLDER'],
            safe_filename,
            as_attachment=False
        )
    except FileNotFoundError:
        return jsonify({
            'error': 'File not found',
            'message': f'Report file {filename} does not exist'
        }), 404


@app.errorhandler(413)
def file_too_large(e):
    """
    Handle file too large errors.

    Returns:
        JSON error response
    """
    return jsonify({
        'error': 'File too large',
        'message': f'Maximum file size is {MAX_FILE_SIZE / 1024 / 1024}MB'
    }), 413


@app.errorhandler(500)
def internal_error(e):
    """
    Handle internal server errors.

    Returns:
        JSON error response
    """
    return jsonify({
        'error': 'Internal server error',
        'message': 'An unexpected error occurred'
    }), 500


if __name__ == '__main__':
    print("=" * 60)
    print("PixelTrace API Server")
    print("=" * 60)
    print("Starting server on http://localhost:5000")
    print("\nAvailable endpoints:")
    print("  GET  /api/health          - Health check")
    print("  GET  /api/analyzers       - List available analyzers")
    print("  POST /api/scan            - Upload and scan image")
    print("  GET  /api/reports/<file>  - Retrieve evidence files")
    print("=" * 60)
    print()

    app.run(debug=True, host='0.0.0.0', port=5000)
