# PixelTrace V3 - Quick Start Guide

## One-Command Start 🚀

```bash
cd V3
./start.sh
```

That's it! The script will:
- ✅ Check/install Python dependencies
- ✅ Kill conflicting processes on ports 5000 & 8080
- ✅ Create/activate virtual environment
- ✅ Start backend API server
- ✅ Start frontend web server
- ✅ Open your browser automatically
- ✅ Show live logs

## Stop Everything

```bash
./stop.sh
```

Gracefully shuts down both servers and cleans up PIDs.

## What You'll See

### 1. Startup Output
```
============================================================
PixelTrace V3 Startup
============================================================
[INFO] Using Python 3.x.x
[INFO] Checking for conflicting processes...
[INFO] Creating new virtual environment...
[SUCCESS] Virtual environment created and activated
[INFO] Installing/updating dependencies...
[SUCCESS] Dependencies installed successfully
[SUCCESS] Backend started successfully (PID: 12345)
[SUCCESS] Frontend started successfully (PID: 12346)
============================================================
PixelTrace V3 is Running!
============================================================
Frontend UI:  http://localhost:8080
Backend API:  http://localhost:5000

Analyzers:    ELA, Clone Detection, Noise Analysis
```

### 2. Browser Opens Automatically
- Beautiful glassmorphism UI
- Drag-and-drop image upload
- Real-time analysis progress

### 3. Upload an Image
- Drag & drop OR click "Choose Image"
- Supports: JPG, PNG, BMP

### 4. Get Results in 3-5 Seconds
- **Verdict**: AUTHENTIC / SUSPICIOUS / TAMPERED
- **Visual Evidence**: Heatmaps showing WHERE tampering occurred
- **3 Analyzer Reports**: ELA, Clone Detection, Noise Analysis

## Troubleshooting

### Port Already in Use
The script automatically kills conflicting processes. If issues persist:
```bash
# Manual kill
lsof -ti:5000 | xargs kill -9
lsof -ti:8080 | xargs kill -9
```

### Dependencies Won't Install
```bash
# Recreate virtual environment
rm -rf venv
./start.sh
```

### Can't See Logs
```bash
# View logs manually
tail -f backend.log
tail -f frontend.log
```

### Browser Doesn't Open
Manually navigate to: http://localhost:8080

## Log Files

- `backend.log` - Flask API logs
- `frontend.log` - HTTP server logs
- `backend.pid` - Backend process ID
- `frontend.pid` - Frontend process ID

## First-Time Setup

The script handles everything automatically:
1. Creates virtual environment (`venv/`)
2. Installs dependencies from `backend/requirements.txt`
3. Creates `uploads/` and `static/evidence/` directories
4. Starts both servers

## Manual Control (Advanced)

If you prefer manual control:

```bash
# Backend only
cd backend
source ../venv/bin/activate
python3 app.py

# Frontend only (new terminal)
cd frontend
python3 -m http.server 8080
```

## Testing the System

### Test with Known Tampere
d Images
1. **Forged Bills** - Duplicated serial numbers
2. **Edited Photos** - Objects removed/added
3. **Social Media Images** - Should mostly pass (compression artifacts)

### Expected Results
- **Authentic images**: Score < 40%, Green verdict
- **Lightly edited**: Score 40-70%, Orange verdict
- **Heavily tampered**: Score > 70%, Red verdict

### Evidence Images
All analysis results include visual evidence:
- **ELA**: Heatmap showing compression inconsistencies
- **Clone**: Matched duplicate regions highlighted
- **Noise**: Noise distribution heatmap

## API Testing (Optional)

Test the API directly:

```bash
# Health check
curl http://localhost:5000/api/health

# Analyze image
curl -X POST -F "image=@/path/to/image.jpg" \
  http://localhost:5000/api/analyze
```

## Performance

- **Startup time**: 5-10 seconds (first time with dependency install)
- **Analysis time**: 3-5 seconds per image
- **Memory usage**: ~200MB
- **Disk space**: ~100MB (no large ML models)

## What's Next?

1. Upload test images
2. Compare results with your friend's HTML ELA tool
3. Notice the superior block-based detection
4. Check out the visual evidence images
5. Try forged bills to see clone detection in action

Enjoy using PixelTrace V3! 🎯
