# PixelTrace - Image Forensics Engine

A modular, scalable image forensics analysis system using **Strategy Pattern** architecture with a decoupled **Client-Server (SOA)** design.

## Architecture Overview

PixelTrace is built with a clean separation between frontend and backend:

```
Frontend (HTML/CSS/JS) <---> REST API <---> Forensic Engine <---> Analyzer Plugins
```

### Design Patterns Used

- **Strategy Pattern**: Pluggable analyzer modules that can be added without modifying core logic
- **Service-Oriented Architecture (SOA)**: Decoupled frontend and backend for maximum flexibility
- **Abstract Base Class**: All analyzers implement the `PixelAnalyzer` interface

## Project Structure

```
/pixel_trace_project
├── /backend                        # REST API Service
│   ├── /analyzers                  # Forensic analysis modules
│   │   ├── __init__.py
│   │   ├── base_analyzer.py        # Abstract Base Class (Interface)
│   │   ├── ela_analyzer.py         # Error Level Analysis
│   │   └── metadata_analyzer.py    # EXIF/Metadata Analysis
│   ├── /utils                      # Helper utilities
│   │   ├── __init__.py
│   │   └── image_loader.py         # Image validation & loading
│   ├── /uploads                    # Temporary file storage
│   ├── /static_reports             # Generated forensic evidence (ELA heatmaps)
│   ├── pixel_trace_engine.py       # Core orchestrator
│   ├── api_server.py               # Flask REST API server
│   └── requirements.txt            # Python dependencies
│
├── /frontend                       # Client UI
│   ├── index.html                  # HTML structure
│   ├── style.css                   # Cyberpunk/Hacker theme
│   └── client.js                   # API client logic
│
└── README.md                       # This file
```

## Features

### Current Analyzers

1. **ELA Analyzer** (Error Level Analysis)
   - Detects compression artifacts
   - Generates visual heatmap of manipulated regions
   - Scores based on error level intensity

2. **Metadata Analyzer**
   - Extracts EXIF data and software signatures
   - Detects editing software traces
   - Identifies timestamp inconsistencies
   - Checks for stripped or missing metadata

### API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/analyzers` | List available analyzers |
| POST | `/api/scan` | Upload and scan image |
| GET | `/api/reports/<filename>` | Retrieve evidence files |

## Installation & Setup

### Prerequisites

- Python 3.10+
- Modern web browser

### Backend Setup

1. Navigate to the backend directory:
```bash
cd backend
```

2. Create a virtual environment (recommended):
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Start the API server:
```bash
python api_server.py
```

The API will be available at `http://localhost:5000`

### Frontend Setup

1. Navigate to the frontend directory:
```bash
cd frontend
```

2. Serve the frontend using any static file server:

**Option 1: Python built-in server**
```bash
python -m http.server 8000
```

**Option 2: Node.js http-server**
```bash
npx http-server -p 8000
```

**Option 3: VS Code Live Server extension**
- Right-click on `index.html` and select "Open with Live Server"

3. Open your browser to `http://localhost:8000`

## Usage

1. **Start Backend**: Run `python api_server.py` in the `backend/` directory
2. **Start Frontend**: Serve the frontend files (see Frontend Setup above)
3. **Upload Image**: Drag and drop or click to browse
4. **Analyze**: Click "Initiate Scan" to run forensic analysis
5. **Review Results**: View scores, evidence images, and detailed reports

## Adding New Analyzers

The system is designed for easy extensibility. To add a new analyzer:

### Step 1: Create the Analyzer Class

Create a new file in `backend/analyzers/` (e.g., `copy_move_detector.py`):

```python
from analyzers.base_analyzer import PixelAnalyzer

class CopyMoveDetector(PixelAnalyzer):
    def scan(self, image_path: str, output_dir: str) -> dict:
        # Your detection logic here

        return {
            'score': 0.5,  # 0.0 to 1.0
            'module_name': self.get_analyzer_name(),
            'evidence_path': '/path/to/evidence.png',  # Optional
            'details': {
                'interpretation': 'Your findings here',
                # ... additional metadata
            }
        }
```

### Step 2: Register the Analyzer

Edit `backend/pixel_trace_engine.py` in the `_register_default_analyzers()` method:

```python
def _register_default_analyzers(self) -> None:
    self.analyzers.append(ELAAnalyzer(quality=90, scale=10))
    self.analyzers.append(MetadataAnalyzer())
    self.analyzers.append(CopyMoveDetector())  # Add your analyzer
```

### Step 3: Update Imports

Add the import in `backend/pixel_trace_engine.py`:

```python
from analyzers.copy_move_detector import CopyMoveDetector
```

That's it! No changes needed to the API or frontend - they will automatically pick up the new analyzer.

## API Response Format

### Successful Scan Response

```json
{
  "success": true,
  "results": {
    "scan_metadata": {
      "timestamp": "2025-12-23T10:30:00",
      "total_analyzers": 2
    },
    "image_info": {
      "filename": "image.jpg",
      "format": "JPEG",
      "width": 1920,
      "height": 1080
    },
    "analyzer_results": [
      {
        "score": 0.45,
        "module_name": "ELAAnalyzer",
        "evidence_url": "/api/reports/ela_result_abc123.png",
        "details": { ... }
      }
    ],
    "summary": {
      "overall_score": 0.45,
      "verdict": "SUSPICIOUS - Moderate manipulation indicators detected"
    }
  }
}
```

## Key Changes from Monolithic Version

### What Changed?

1. **Separated Frontend and Backend**
   - Backend is now a pure JSON REST API (no HTML rendering)
   - Frontend is standalone (can be deployed separately)

2. **Updated Output Paths**
   - `pixel_trace_engine.py` now saves evidence to `./static_reports` by default
   - API converts local file paths to URLs (`/api/reports/<filename>`)

3. **Added Metadata Analyzer**
   - New forensic module for EXIF analysis
   - Automatically registered in the engine

4. **CORS Enabled**
   - Backend uses `flask-cors` to allow cross-origin requests
   - Frontend can run on different port/domain

### What Stayed the Same?

- Core analyzer logic (ELA algorithm unchanged)
- Strategy Pattern architecture
- Image validation and loading utilities
- JSON report structure

## Deployment Considerations

### Production Deployment

For production use:

1. **Backend**:
   - Use a production WSGI server (gunicorn, uwsgi)
   - Set `debug=False` in `api_server.py`
   - Configure proper CORS origins (not wildcard `*`)
   - Use environment variables for configuration

2. **Frontend**:
   - Deploy static files to CDN or web server (nginx, Apache)
   - Update `API_BASE_URL` in `client.js` to production API URL
   - Enable HTTPS

3. **Storage**:
   - Consider cloud storage for uploads and reports (AWS S3, etc.)
   - Implement cleanup routine for old files

## Troubleshooting

### Backend Issues

**Problem**: `ModuleNotFoundError`
- **Solution**: Ensure you're in the `backend/` directory and virtual environment is activated

**Problem**: Port 5000 already in use
- **Solution**: Change port in `api_server.py`: `app.run(port=5001)`

**Problem**: CORS errors
- **Solution**: Ensure `flask-cors` is installed and CORS is enabled

### Frontend Issues

**Problem**: API connection failed
- **Solution**: Verify backend is running on `http://localhost:5000`

**Problem**: Images not displaying
- **Solution**: Check browser console for CORS errors, verify evidence files exist in `backend/static_reports/`

## License

This project is provided as-is for educational and research purposes.

## Contributing

To add new features:

1. Create new analyzer modules following the `PixelAnalyzer` interface
2. Register them in `pixel_trace_engine.py`
3. Test with the existing API and frontend

The modular design ensures new analyzers work seamlessly without frontend changes!
