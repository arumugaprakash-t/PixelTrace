#!/bin/bash

##############################################################################
# PixelTrace Startup Script
#
# This script:
# 1. Kills any existing processes on ports 5001 (backend) and 8000 (frontend)
# 2. Starts the Flask backend API server
# 3. Starts the frontend HTTP server
# 4. Provides clear status messages and error handling
##############################################################################

set -e  # Exit on error

# Color codes for pretty output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PORT=5001
FRONTEND_PORT=8000
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# Function to print colored messages
print_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to kill process on a specific port
kill_port() {
    local port=$1
    local pids=$(lsof -ti:$port 2>/dev/null)

    if [ -n "$pids" ]; then
        print_warning "Killing existing process(es) on port $port: $pids"
        echo "$pids" | xargs kill -9 2>/dev/null || true
        sleep 1
        print_success "Port $port is now free"
    else
        print_info "Port $port is available"
    fi
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Print banner
echo ""
echo "============================================================"
echo "           PixelTrace Image Forensics Engine"
echo "============================================================"
echo ""

# Check Python installation
if ! command_exists python3; then
    print_error "Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

print_info "Python version: $(python3 --version)"

# Check if backend directory exists
if [ ! -d "$BACKEND_DIR" ]; then
    print_error "Backend directory not found: $BACKEND_DIR"
    exit 1
fi

# Check if frontend directory exists
if [ ! -d "$FRONTEND_DIR" ]; then
    print_error "Frontend directory not found: $FRONTEND_DIR"
    exit 1
fi

# Check if virtual environment exists
if [ -d "$PROJECT_ROOT/venv" ]; then
    print_info "Found virtual environment at $PROJECT_ROOT/venv"
    PYTHON_CMD="$PROJECT_ROOT/venv/bin/python3"
    PIP_CMD="$PROJECT_ROOT/venv/bin/pip"
else
    print_warning "No virtual environment found. Using system Python."
    print_warning "Consider creating one with: python3 -m venv venv"
    PYTHON_CMD="python3"
    PIP_CMD="pip3"
fi

# Check if requirements are installed
print_info "Checking dependencies..."
if ! $PYTHON_CMD -c "import flask" 2>/dev/null; then
    print_warning "Flask not found. Installing dependencies..."
    cd "$BACKEND_DIR"
    $PIP_CMD install -r requirements.txt
    cd "$PROJECT_ROOT"
fi

# Kill existing processes on required ports
print_info "Checking for port conflicts..."
kill_port $BACKEND_PORT
kill_port $FRONTEND_PORT

# Create necessary directories
print_info "Creating required directories..."
mkdir -p "$BACKEND_DIR/uploads"
mkdir -p "$BACKEND_DIR/static_reports"
mkdir -p "$BACKEND_DIR/weights"
print_success "Directories created"

# Start backend server
print_info "Starting backend API server on port $BACKEND_PORT..."
cd "$BACKEND_DIR"
$PYTHON_CMD api_server.py > ../backend.log 2>&1 &
BACKEND_PID=$!
echo $BACKEND_PID > ../backend.pid
print_success "Backend started (PID: $BACKEND_PID)"

# Wait for backend to initialize
sleep 2

# Check if backend is running
if kill -0 $BACKEND_PID 2>/dev/null; then
    print_success "Backend is running successfully"
else
    print_error "Backend failed to start. Check backend.log for details."
    exit 1
fi

# Start frontend server
print_info "Starting frontend HTTP server on port $FRONTEND_PORT..."
cd "$FRONTEND_DIR"
$PYTHON_CMD -m http.server $FRONTEND_PORT > ../frontend.log 2>&1 &
FRONTEND_PID=$!
echo $FRONTEND_PID > ../frontend.pid
print_success "Frontend started (PID: $FRONTEND_PID)"

# Wait for frontend to initialize
sleep 1

# Check if frontend is running
if kill -0 $FRONTEND_PID 2>/dev/null; then
    print_success "Frontend is running successfully"
else
    print_error "Frontend failed to start. Check frontend.log for details."
    kill $BACKEND_PID 2>/dev/null || true
    exit 1
fi

# Print success message
echo ""
echo "============================================================"
print_success "PixelTrace is now running!"
echo "============================================================"
echo ""
echo "  Backend API:  http://localhost:$BACKEND_PORT"
echo "  Frontend UI:  http://localhost:$FRONTEND_PORT"
echo ""
echo "  Backend PID:  $BACKEND_PID (logs: backend.log)"
echo "  Frontend PID: $FRONTEND_PID (logs: frontend.log)"
echo ""
echo "To stop the servers, run: ./stop.sh"
echo "Or manually kill processes: kill $BACKEND_PID $FRONTEND_PID"
echo ""
echo "============================================================"
echo ""

# Open browser (optional - comment out if not desired)
if command_exists open; then
    print_info "Opening browser..."
    sleep 2
    open "http://localhost:$FRONTEND_PORT" 2>/dev/null || true
elif command_exists xdg-open; then
    print_info "Opening browser..."
    sleep 2
    xdg-open "http://localhost:$FRONTEND_PORT" 2>/dev/null || true
fi

# Keep script running and show logs
print_info "Tailing logs (Ctrl+C to stop viewing, servers will continue running)..."
echo ""
tail -f "$PROJECT_ROOT/backend.log" "$PROJECT_ROOT/frontend.log"
