# PixelTrace V3 - Focused Forensic Analysis

**Simplified, production-ready image forgery detection system.**

## Why V3?

V3 strips away complexity and focuses on what actually matters for detecting forged bills and tampered images:

- ✅ **3 Core Analyzers** (ELA, Clone, Noise) - not 7
- ✅ **No heavy ML models** - instant startup, no 2GB downloads
- ✅ **Simple, clear verdicts** - AUTHENTIC / SUSPICIOUS / TAMPERED
- ✅ **Fast processing** - results in seconds
- ✅ **Easy to deploy** - minimal dependencies

### Superior to Basic ELA Tools

Our ELA analyzer beats simple browser-based ELA tools:
- **Multi-quality analysis** (90%, 95%, 85%) - harder to evade
- **Block-based localization** - shows WHERE tampering occurred
- **Statistical scoring** - not just simple thresholds
- **PLUS** clone detection and noise analysis for comprehensive coverage

## Quick Start

### One-Command Start (Recommended)

```bash
cd V3
./start.sh
```

The script automatically:
- ✅ Creates/activates virtual environment
- ✅ Installs dependencies
- ✅ Kills conflicting processes
- ✅ Starts backend (port 5000) and frontend (port 8080)
- ✅ Opens browser automatically
- ✅ Shows live logs

### Stop Everything

```bash
./stop.sh
```

### Manual Start (Alternative)

If you prefer manual control:

#### 1. Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
cd backend
pip install -r requirements.txt
```

#### 2. Start Backend

```bash
cd backend
python app.py
```

Backend runs on `http://localhost:5000`

#### 3. Start Frontend

In another terminal:

```bash
cd frontend
python -m http.server 8080
```

Frontend runs on `http://localhost:8080`

### Analyze Images

1. Open `http://localhost:8080` in your browser
2. Upload or drag-and-drop an image
3. Get instant results with visual evidence in 3-5 seconds

## Architecture

```
Simple Flask API
    ↓
3 Forensic Analyzers
    ↓
Clear Verdict (Pass/Suspicious/Fail)
```

### The 3 Analyzers

1. **ELA (Error Level Analysis)** - Enhanced version
   - Multiple compression qualities
   - Block-based suspicious region detection
   - Statistical scoring

2. **Clone Detection** - ORB feature matching
   - Detects copy-move forgery
   - Critical for bill forgery (duplicated serial numbers)
   - Visual evidence showing matched regions

3. **Noise Analysis** - Variance analysis
   - Detects inconsistent noise patterns
   - Catches healing brush / clone stamp tools
   - Heatmap showing noise distribution

## Use Cases

### Forged Bills
- Detects duplicated serial numbers (Clone Detection)
- Spots editing of denominations (ELA + Noise)
- Identifies watermark tampering (Clone Detection)

### Edited Images
- Detects removed/added objects (ELA)
- Catches copy-paste manipulation (Clone Detection)
- Identifies region smoothing/healing (Noise Analysis)

## API Endpoints

### `GET /api/health`
Health check and service info

### `POST /api/analyze`
Analyze uploaded image

**Request:** multipart/form-data with 'image' field
**Response:**
```json
{
  "success": true,
  "verdict": {
    "result": "AUTHENTIC|SUSPICIOUS|TAMPERED",
    "color": "green|orange|red",
    "score": 0.0-1.0,
    "summary": "..."
  },
  "analysis": [
    {
      "analyzer": "ELA",
      "score": 0.0-1.0,
      "confidence": "Low|Medium|High",
      "evidence_url": "/api/evidence/...",
      "details": {...}
    },
    ...
  ]
}
```

### `GET /api/evidence/<filename>`
Serve evidence images (heatmaps, visualizations)

## How It Works

### Verdict Calculation

- **Clone Score > 0.8** → Immediate TAMPERED (smoking gun)
- **Overall Score > 0.7** → TAMPERED
- **Overall Score > 0.4** → SUSPICIOUS
- **Otherwise** → AUTHENTIC

Weighted formula:
```
Overall = 0.3 × ELA + 0.5 × Clone + 0.2 × Noise
```

Clone detection has highest weight because it's the most definitive evidence.

## File Structure

```
V3/
├── backend/
│   ├── analyzers/
│   │   ├── base_analyzer.py      # Abstract interface
│   │   ├── ela_analyzer.py       # Enhanced ELA
│   │   ├── clone_analyzer.py     # Clone detection
│   │   └── noise_analyzer.py     # Noise analysis
│   ├── app.py                    # Flask API
│   └── requirements.txt          # Minimal dependencies
├── frontend/
│   └── index.html                # Modern UI
├── uploads/                      # Temp uploads
└── static/
    └── evidence/                 # Generated evidence images
```

## Advantages Over V1 & V2

### vs V1
- ❌ V1: 7 analyzers (too many, overlap)
- ✅ V3: 3 focused analyzers
- ❌ V1: Heavy dependencies (torch, transformers, 2GB models)
- ✅ V3: Lightweight (only opencv, numpy, Pillow)
- ❌ V1: Complex verdict system with 3 tiers
- ✅ V3: Simple weighted score
- ❌ V1: Startup time: ~30 seconds (model loading)
- ✅ V3: Startup time: <5 seconds

### vs V2
- ❌ V2: Neural network requires training
- ✅ V3: Works out of the box
- ❌ V2: Only ELA (single technique)
- ✅ V3: 3 complementary techniques
- ❌ V2: Requires user feedback to improve
- ✅ V3: Deterministic, reliable results

## Production Deployment

For production use:

1. Use **gunicorn** instead of Flask dev server:
   ```bash
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

2. Serve frontend with **nginx** or deploy to static hosting

3. Configure **CORS** for your domain (edit `app.py`)

4. Set up **file cleanup** cron job for old evidence files

5. Add **rate limiting** to prevent abuse

## Performance

- **Startup time:** <5 seconds
- **Analysis time:** 3-5 seconds per image
- **Memory usage:** ~200MB
- **Disk space:** <100MB (no large models)

## Troubleshooting

### Port 5000 already in use
```bash
# Change port in app.py (last line)
app.run(debug=True, host='0.0.0.0', port=5001)
```

### OpenCV issues on macOS
```bash
brew install opencv
pip install opencv-python-headless --force-reinstall
```

### CORS errors
Make sure backend is running and check browser console for exact error.

## Testing

Test with known tampered/authentic images:
- Forged bills with duplicated serial numbers
- Edited photos from image editing tools
- Social media compressed images (should pass)
- Screenshots (may show low-level manipulation)

## License

MIT License - Free for personal and commercial use

## Credits

Built with forensic research best practices. ELA, Clone Detection, and Noise Analysis are established techniques in digital forensics.
