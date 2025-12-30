# PixelTrace Startup Guide

## Quick Start

### Starting the Application

```bash
./start.sh
```

This will:
- Kill any existing processes on ports 5001 (backend) and 8000 (frontend)
- Start the Flask backend API server
- Start the frontend HTTP server
- Automatically open your browser to http://localhost:8000
- Display live logs from both servers

### Stopping the Application

```bash
./stop.sh
```

This will gracefully shut down both backend and frontend servers.

---

## What the Scripts Do

### start.sh

**Features:**
- Checks for Python installation
- Detects and uses virtual environment if available
- Automatically kills conflicting processes on ports 5001 and 8000
- Verifies dependencies are installed
- Creates necessary directories (uploads, static_reports, weights)
- Starts backend Flask API server on port 5001
- Starts frontend HTTP server on port 8000
- Saves process IDs for clean shutdown
- Opens browser automatically (macOS/Linux)
- Displays live logs from both servers

**Logs:**
- Backend logs: `backend.log`
- Frontend logs: `frontend.log`

### stop.sh

**Features:**
- Reads saved process IDs
- Gracefully terminates backend and frontend servers
- Cleans up PID files
- Double-checks ports are freed

---

## Service Endpoints

### Backend API (Port 5001)

- **Health Check:** http://localhost:5001/api/health
- **List Analyzers:** http://localhost:5001/api/analyzers
- **Scan Image:** POST to http://localhost:5001/api/scan
- **View Reports:** http://localhost:5001/api/reports/[filename]

### Frontend UI (Port 8000)

- **Main Interface:** http://localhost:8000

---

## All 7 Analyzers Registered

The engine now includes:

1. **ELAAnalyzerV2** - Error Level Analysis (detects compression artifacts)
2. **MetadataAnalyzer** - EXIF metadata analysis (fixed scoring for social media images)
3. **NoiseAnalyzer** - Noise variance analysis (detects cloning/smoothing)
4. **CloneAnalyzer** - Copy-move forgery detection (ORB feature matching)
5. **PCAAnalyzer** - Principal Component Analysis (statistical anomalies)
6. **AIGeneratedAnalyzer** - AI generation detection (Hugging Face transformer)
7. **SplicingAnalyzer** - Deep splicing detection (ResNet-based forensic model)

---

## Troubleshooting

### Port Already in Use

The start script automatically handles this by killing conflicting processes.

If you encounter issues:
```bash
# Manually kill processes on port 5001
lsof -ti:5001 | xargs kill -9

# Manually kill processes on port 8000
lsof -ti:8000 | xargs kill -9
```

### Dependencies Not Installed

```bash
# Install/update dependencies
cd backend
pip install -r requirements.txt
```

### Virtual Environment Setup (Recommended)

```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Linux/macOS
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r backend/requirements.txt
```

### Deep Learning Models

**AIGeneratedAnalyzer:**
- Model downloads automatically on first use (~1-2GB)
- Requires internet connection for initial download
- Cached locally after first use

**SplicingAnalyzer:**
- Requires manual weight file at `backend/weights/splicing_weights.pth`
- If missing, analyzer returns score 0.0 with informative message
- Other analyzers continue to work normally

---

## Development Mode

Both servers run in development mode:
- Backend: Flask debug mode enabled
- Frontend: Python http.server

**For Production:**
- Use Gunicorn or uWSGI for backend
- Use Nginx or Apache for frontend static files
- Set `debug=False` in api_server.py

---

## Manual Start (Alternative)

If you prefer to start servers manually:

### Backend
```bash
cd backend
python3 api_server.py
```

### Frontend
```bash
cd frontend
python3 -m http.server 8000
```

---

## System Requirements

- Python 3.8 or higher
- 4GB RAM minimum (8GB recommended for AI models)
- 5GB disk space for models and cache
- macOS, Linux, or Windows (WSL recommended)

---

## Next Steps

1. Upload an image via the web interface
2. Click "Initiate Scan"
3. View results from all 7 analyzers
4. Check evidence images and heatmaps
5. Review the detailed JSON report

Enjoy using PixelTrace!
