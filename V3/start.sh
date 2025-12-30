#!/bin/bash

##############################################################################
# PixelTrace V3 Startup Script
#
# This script:
# 1. Kills any existing processes on ports 5000 (backend) and 8080 (frontend)
# 2. Checks/installs dependencies
# 3. Starts the Flask backend API server
# 4. Starts the frontend HTTP server
# 5. Opens browser automatically
##############################################################################

set -e  # Exit on error

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Configuration
BACKEND_PORT=5001  # Using 5001 to avoid macOS AirPlay Receiver on 5000
FRONTEND_PORT=8080
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# Print functions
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

print_header() {
    echo -e "${CYAN}"
    echo "============================================================"
    echo "$1"
    echo "============================================================"
    echo -e "${NC}"
}

# Kill process on specific port (ALWAYS kills, even if from other apps)
kill_port() {
    local port=$1

    # Try up to 3 times to kill the process
    for i in {1..3}; do
        local pids=$(lsof -ti:$port 2>/dev/null)

        if [ -z "$pids" ]; then
            # Port is free
            return 0
        fi

        print_warning "Port $port in use by PID $pids - killing (attempt $i/3)"
        kill -9 $pids 2>/dev/null || true
        sleep 2
    done

    # Final check
    local final_pids=$(lsof -ti:$port 2>/dev/null)
    if [ -n "$final_pids" ]; then
        print_error "Could not free port $port. Please manually kill PID $final_pids or disable AirPlay Receiver in System Settings."
        exit 1
    fi

    print_success "Port $port freed"
}

# Check if Python is installed
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 not found. Please install Python 3.8 or higher."
        exit 1
    fi

    local python_version=$(python3 --version 2>&1 | awk '{print $2}')
    print_info "Using Python $python_version"
}

# Detect or create virtual environment
setup_venv() {
    print_info "Checking virtual environment..."

    # Check if already in a virtual environment
    if [ -n "$VIRTUAL_ENV" ]; then
        print_success "Already in virtual environment: $VIRTUAL_ENV"
        return 0
    fi

    # Look for existing venv
    if [ -d "$PROJECT_ROOT/venv" ]; then
        print_info "Found existing venv, activating..."
        source "$PROJECT_ROOT/venv/bin/activate"
        print_success "Virtual environment activated"
        return 0
    fi

    # Create new venv
    print_info "Creating new virtual environment..."
    python3 -m venv "$PROJECT_ROOT/venv"
    source "$PROJECT_ROOT/venv/bin/activate"
    print_success "Virtual environment created and activated"
}

# Install dependencies
install_dependencies() {
    print_info "Installing/updating dependencies..."

    cd "$BACKEND_DIR"

    # Upgrade pip quietly
    pip install --upgrade pip -q 2>/dev/null || true

    # Install requirements
    if pip install -q -r requirements.txt; then
        print_success "Dependencies installed successfully"
    else
        print_error "Failed to install dependencies"
        exit 1
    fi

    cd "$PROJECT_ROOT"
}

# Create necessary directories
create_directories() {
    print_info "Creating necessary directories..."

    # Only need evidence folder - uploads use temp files now
    mkdir -p "$PROJECT_ROOT/static/evidence"

    print_success "Directories created"
}

# Start backend server
start_backend() {
    print_info "Starting backend server on port $BACKEND_PORT..."

    cd "$BACKEND_DIR"

    # Start Flask in background and log to file
    nohup python3 app.py > "$PROJECT_ROOT/backend.log" 2>&1 &
    BACKEND_PID=$!

    # Save PID
    echo $BACKEND_PID > "$PROJECT_ROOT/backend.pid"

    # Wait a moment and check if it's still running
    sleep 2

    if kill -0 $BACKEND_PID 2>/dev/null; then
        print_success "Backend started successfully (PID: $BACKEND_PID)"
        return 0
    else
        print_error "Backend failed to start. Check backend.log for details."
        cat "$PROJECT_ROOT/backend.log"
        exit 1
    fi
}

# Start frontend server
start_frontend() {
    print_info "Starting frontend server on port $FRONTEND_PORT..."

    cd "$FRONTEND_DIR"

    # Start HTTP server in background
    nohup python3 -m http.server $FRONTEND_PORT > "$PROJECT_ROOT/frontend.log" 2>&1 &
    FRONTEND_PID=$!

    # Save PID
    echo $FRONTEND_PID > "$PROJECT_ROOT/frontend.pid"

    # Wait a moment and check if it's still running
    sleep 1

    if kill -0 $FRONTEND_PID 2>/dev/null; then
        print_success "Frontend started successfully (PID: $FRONTEND_PID)"
        return 0
    else
        print_error "Frontend failed to start. Check frontend.log for details."
        cat "$PROJECT_ROOT/frontend.log"
        exit 1
    fi
}

# Open browser
open_browser() {
    print_info "Opening browser..."

    sleep 1  # Give servers a moment to fully start

    # Detect OS and open browser
    if [[ "$OSTYPE" == "darwin"* ]]; then
        # macOS
        open "http://localhost:$FRONTEND_PORT"
    elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
        # Linux
        if command -v xdg-open &> /dev/null; then
            xdg-open "http://localhost:$FRONTEND_PORT"
        elif command -v gnome-open &> /dev/null; then
            gnome-open "http://localhost:$FRONTEND_PORT"
        fi
    else
        print_warning "Could not detect browser. Please open http://localhost:$FRONTEND_PORT manually"
    fi
}

# Display status
display_status() {
    print_header "PixelTrace V3 is Running!"

    echo -e "${CYAN}Frontend UI:${NC}  http://localhost:$FRONTEND_PORT"
    echo -e "${CYAN}Backend API:${NC}  http://localhost:$BACKEND_PORT"
    echo ""
    echo -e "${CYAN}Analyzers:${NC}    ELA, Clone Detection, Noise Analysis"
    echo ""
    echo -e "${YELLOW}Logs:${NC}"
    echo "  Backend:  $PROJECT_ROOT/backend.log"
    echo "  Frontend: $PROJECT_ROOT/frontend.log"
    echo ""
    echo -e "${YELLOW}To stop:${NC} ./stop.sh"
    echo ""
    echo "============================================================"
    echo ""

    # Show live backend logs
    print_info "Showing live backend logs (Ctrl+C to stop viewing logs):"
    echo ""
    tail -f "$PROJECT_ROOT/backend.log" 2>/dev/null || true
}

# Main execution
main() {
    print_header "PixelTrace V3 Startup"

    # Step 1: Check Python
    check_python

    # Step 2: ALWAYS kill conflicting processes (force clear ports)
    print_info "Force clearing ports $BACKEND_PORT and $FRONTEND_PORT..."
    kill_port $BACKEND_PORT
    kill_port $FRONTEND_PORT
    print_success "Ports cleared and ready"

    # Step 3: Setup virtual environment
    setup_venv

    # Step 4: Install dependencies
    install_dependencies

    # Step 5: Create directories
    create_directories

    # Step 6: Start backend
    start_backend

    # Step 7: Start frontend
    start_frontend

    # Step 8: Open browser
    open_browser

    # Step 9: Display status and logs
    display_status
}

# Trap Ctrl+C to prevent accidental shutdown
trap "echo ''; print_warning 'To stop servers, run: ./stop.sh'; exit 0" INT

# Run main function
main
