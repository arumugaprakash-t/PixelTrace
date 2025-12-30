# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

PixelTrace is an image forensics analysis system with multiple versions:
- **V1**: Full-featured client-server architecture with 7 forensic analyzers and unified verdict engine
- **V2**: Simplified MVP with dual-stream neural network (EfficientNet) and online learning
- **V3**: Production-ready system with 3 focused analyzers (ELA, Clone, Noise) - **RECOMMENDED**

The recommended version is **V3** for practical forgery detection (bills, documents, edited images).

## Common Commands

### Starting the Application (V3 - Recommended)

```bash
# Quick start with script
./start.sh

# Or manually:
# Terminal 1 - Backend
cd V3/backend
python3 app.py

# Terminal 2 - Frontend
cd V3/frontend
python3 -m http.server 8080
```

Frontend: http://localhost:8080
Backend API: http://localhost:5000

### Starting the Application (V1)

```bash
# Start both backend (port 5001) and frontend (port 8000)
./start.sh

# Stop all services
./stop.sh
```

The `start.sh` script automatically:
- Kills conflicting processes on ports 5001 and 8000
- Creates necessary directories (uploads, static_reports, weights)
- Starts Flask backend API
- Starts frontend HTTP server
- Opens browser to http://localhost:8000

### Manual Server Management (V1)

```bash
# Backend only
cd V1/backend
python3 api_server.py

# Frontend only (from V1 directory)
cd frontend
python3 -m http.server 8000
```

### Testing and Development (V1)

```bash
# Run batch testing
cd V1
python3 batch_test.py

# Test API health
curl http://localhost:5001/api/health

# List available analyzers
curl http://localhost:5001/api/analyzers
```

### Dependencies

```bash
# Install V1 dependencies
cd V1/backend
pip install -r requirements.txt

# Key packages: Pillow, numpy, scipy, opencv-python-headless,
# scikit-learn, Flask, flask-cors, transformers, torch, torchvision
```

## Architecture

### V3: Focused Production System (RECOMMENDED)

**Design**: Simplified Flask API with 3 core analyzers

```
Flask API (port 5000)
    ↓
3 Forensic Analyzers
    ↓
Simple Weighted Verdict (Pass/Suspicious/Fail)
```

#### Why V3 is Better

**Advantages:**
- ✅ **Lightweight** - No PyTorch, no transformers (only opencv, numpy, Pillow)
- ✅ **Fast startup** - <5 seconds (vs 30+ seconds for V1)
- ✅ **Focused** - 3 complementary analyzers, no overlap
- ✅ **Production-ready** - Clear verdicts, visual evidence
- ✅ **Easy to deploy** - Minimal dependencies, simple architecture

**What V3 Removes from V1:**
- ❌ PCA Analyzer (overlaps with ELA/Noise)
- ❌ AI Generation Detection (not needed for bills/documents)
- ❌ Splicing Detector (heavy model, overlaps with ELA)
- ❌ Complex 3-tier verdict system
- ❌ Heavy ML dependencies

#### The 3 V3 Analyzers

1. **ELA (Enhanced)** - `V3/backend/analyzers/ela_analyzer.py`
   - **Superior to basic ELA tools**
   - Multi-quality analysis (90%, 95%, 85%) instead of single quality
   - Block-based localization (shows WHERE tampering occurred)
   - Statistical scoring (not just threshold)
   - Generates heatmap with suspicious regions highlighted

2. **Clone Detection** - `V3/backend/analyzers/clone_analyzer.py`
   - ORB feature matching
   - Critical for bill forgery (duplicated serial numbers, watermarks)
   - Visual evidence showing matched regions
   - Definitive evidence (smoking gun)

3. **Noise Analysis** - `V3/backend/analyzers/noise_analyzer.py`
   - Detects inconsistent noise patterns
   - Catches healing brush, clone stamp tools
   - Heatmap showing noise distribution
   - Finds unnaturally smooth regions

#### V3 Verdict Calculation

```
Overall = 0.3 × ELA + 0.5 × Clone + 0.2 × Noise
```

- Clone detection has **highest weight** (0.5) - most definitive evidence
- Clone score > 0.8 → Immediate TAMPERED verdict (smoking gun)
- Overall > 0.7 → TAMPERED
- Overall > 0.4 → SUSPICIOUS
- Otherwise → AUTHENTIC

#### V3 API Endpoints

- `GET /api/health` - Health check
- `POST /api/analyze` - Analyze image (multipart/form-data)
- `GET /api/evidence/<filename>` - Serve evidence images

#### V3 Dependencies

Only 5 packages (no heavy ML):
```
Flask>=3.0.0
flask-cors>=4.0.0
Pillow>=10.0.0
numpy>=1.24.0
opencv-python-headless>=4.8.0
```

Total install size: <200MB (vs 2GB+ for V1)

### V1: Client-Server Architecture

**Design Pattern**: Strategy Pattern with Service-Oriented Architecture (SOA)

```
Frontend (HTML/CSS/JS)
    ↓ REST API
Flask Backend API (port 5001)
    ↓
PixelTraceEngine (Orchestrator)
    ↓
7 Analyzer Plugins → VerdictEngine → Unified Risk Score (0-100)
```

#### Core Components

1. **PixelTraceEngine** (`V1/backend/pixel_trace_engine.py`)
   - Main orchestrator coordinating all analyzers
   - Manages analyzer registration and execution
   - Integrates with VerdictEngine for unified scoring
   - Entry point: `run_full_scan(image_path, output_folder, save_artifacts=True)`

2. **VerdictEngine** (`V1/backend/verdict_engine.py`)
   - Aggregates results from all analyzers into unified 0-100 risk score
   - Uses 3-tier weighted scoring system:
     - **Tier 1**: Hard Evidence (clone detection, editing software) - highest weight
     - **Tier 2**: AI Detection (deep learning models) - moderate-high weight
     - **Tier 3**: Statistical Corroboration (ELA, noise, PCA) - corroborative weight
   - Thresholds: 0-39 (Green/Authentic), 40-79 (Orange/Suspicious), 80-100 (Red/Manipulated)

3. **API Server** (`V1/backend/api_server.py`)
   - Flask REST API with CORS enabled
   - Endpoints: `/api/health`, `/api/analyzers`, `/api/scan`, `/api/reports/<filename>`
   - Runs on port 5001 by default
   - Handles file uploads, cleanup, and evidence serving

4. **Analyzer System** (`V1/backend/analyzers/`)
   - All analyzers inherit from `PixelAnalyzer` abstract base class
   - Must implement `scan(image_path, output_dir)` returning dict with:
     - `score` (float 0.0-1.0)
     - `module_name` (str)
     - `evidence_path` (optional str)
     - `details` (dict)

#### The 7 Analyzers

1. **ELAAnalyzerV2** - Error Level Analysis (compression artifacts, localized detection)
2. **MetadataAnalyzer** - EXIF/metadata analysis (editing software, timestamps)
3. **NoiseAnalyzer** - Noise variance analysis (cloning, healing, smoothing detection)
4. **CloneAnalyzer** - Copy-move forgery detection (ORB feature matching)
5. **PCAAnalyzer** - Principal Component Analysis (statistical anomalies)
6. **AIGeneratedAnalyzer** - AI generation detection (Hugging Face transformer, Midjourney/DALL-E/Stable Diffusion)
7. **SplicingAnalyzer** - Deep splicing detection (ResNet-based forensic model)

### V2: Neural Network MVP

**Design Pattern**: Dual-stream CNN with online learning

```
Image → [RGB Stream + ELA Stream] → DualStreamForensicNet → Authenticity Score
                                          ↓
                                    User Feedback → Online Fine-tuning
```

- Single Flask app with template rendering (port 5000)
- EfficientNet-based dual stream architecture
- Feature caching for user feedback loop
- Files automatically deleted after analysis

## Adding New Analyzers (V1)

### Step 1: Create Analyzer Class

Create `V1/backend/analyzers/your_analyzer.py`:

```python
from analyzers.base_analyzer import PixelAnalyzer

class YourAnalyzer(PixelAnalyzer):
    def scan(self, image_path: str, output_dir: str) -> dict:
        # Your analysis logic

        # If output_dir is None, don't save files (artifacts disabled)

        return {
            'score': 0.5,  # 0.0-1.0
            'module_name': self.get_analyzer_name(),
            'evidence_path': '/path/to/evidence.png',  # Optional
            'details': {
                'interpretation': 'Your findings',
                # ... additional metadata
            }
        }
```

### Step 2: Register Analyzer

In `V1/backend/pixel_trace_engine.py`, modify `_register_default_analyzers()`:

```python
from analyzers.your_analyzer import YourAnalyzer

def _register_default_analyzers(self) -> None:
    # ... existing analyzers ...
    self.analyzers.append(YourAnalyzer())
```

### Step 3: (Optional) Update Verdict Weights

If your analyzer provides critical evidence, update `V1/backend/verdict_engine.py` to include it in the verdict calculation. Hard evidence (clone detection, editing software) gets highest weight, AI detection gets moderate-high weight, statistical methods get corroborative weight.

## Key Design Decisions

### Strategy Pattern Benefits
- Analyzers are completely decoupled from the engine
- New analyzers work automatically without API/frontend changes
- Each analyzer can fail independently without breaking the system

### Verdict Engine Philosophy
- Hard evidence (clone detection, editing software signatures) outweighs statistical anomalies
- Multiple statistical indicators together = strong corroboration
- Single statistical outlier = low weight (possible false positive)
- Social media images often have stripped metadata (low weight)

### API Design
- Backend runs on port 5001 (not 5000) to avoid conflicts
- Evidence files converted to `/api/reports/<filename>` URLs for frontend
- Uploaded files cleaned up immediately after processing
- `save_artifacts` parameter in engine controls file generation

### Model Files
- **AIGeneratedAnalyzer**: Downloads model automatically (~1-2GB on first use)
- **SplicingAnalyzer**: Requires manual weights file at `V1/backend/weights/splicing_weights.pth`
  - If missing, returns score 0.0 with informative message
  - Other analyzers continue normally

## File Locations

### Backend (V1)
- Main engine: `V1/backend/pixel_trace_engine.py`
- Verdict system: `V1/backend/verdict_engine.py`
- API server: `V1/backend/api_server.py`
- Analyzers: `V1/backend/analyzers/*.py`
- Utilities: `V1/backend/utils/image_loader.py`
- Uploads: `V1/backend/uploads/` (temporary)
- Evidence: `V1/backend/static_reports/` (ELA heatmaps, etc.)
- Logs: `V1/backend.log`, `V1/frontend.log`

### Frontend (V1)
- UI: `V1/frontend/index.html`
- Client logic: `V1/frontend/client.js`
- Styling: `V1/frontend/style.css`

### Documentation (V1)
- `V1/README.md` - Architecture overview
- `V1/STARTUP_GUIDE.md` - Quick start and scripts
- `V1/VERDICT_ENGINE_GUIDE.md` - Verdict system details
- `V1/CLONE_DETECTION_GUIDE.md` - Clone analyzer specifics
- `V1/NOISE_ANALYZER_GUIDE.md` - Noise analyzer specifics

## Important Notes

### Port Configuration
- Backend API: **5001** (not 5000 as in V2)
- Frontend: **8000**

### Scoring Conventions
- Individual analyzers return 0.0-1.0 (0.0 = authentic, 1.0 = manipulated)
- Verdict engine returns 0-100 risk score with clear thresholds
- Legacy `overall_score` is average of all analyzer scores (for backward compatibility)

### CORS and Deployment
- CORS is enabled for all origins in development
- For production: Use gunicorn/uwsgi, set `debug=False`, configure specific CORS origins
- Frontend can be deployed separately (static files)

### Error Handling
- Analyzers can fail individually - errors are captured in results
- VerdictEngine handles missing analyzer results gracefully
- API always returns valid JSON even on errors

### Virtual Environments
- V1 uses `temp_env/` or `venv/`
- V2 uses `venv/`
- Scripts auto-detect and activate virtual environments
