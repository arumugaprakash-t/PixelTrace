#!/bin/bash

##############################################################################
# PixelTrace V3 Shutdown Script
#
# Gracefully shuts down both backend and frontend servers
##############################################################################

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# Configuration
BACKEND_PORT=5000
FRONTEND_PORT=8080
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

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

echo ""
echo -e "${BLUE}============================================================${NC}"
echo -e "${BLUE}PixelTrace V3 Shutdown${NC}"
echo -e "${BLUE}============================================================${NC}"
echo ""

# Function to stop process by PID file
stop_by_pid_file() {
    local service_name=$1
    local pid_file=$2

    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")

        if kill -0 $pid 2>/dev/null; then
            print_info "Stopping $service_name (PID: $pid)..."
            kill $pid 2>/dev/null
            sleep 1

            # Force kill if still running
            if kill -0 $pid 2>/dev/null; then
                print_warning "Force killing $service_name..."
                kill -9 $pid 2>/dev/null
            fi

            print_success "$service_name stopped"
        else
            print_warning "$service_name not running (stale PID file)"
        fi

        # Remove PID file
        rm -f "$pid_file"
    else
        print_info "No PID file for $service_name"
    fi
}

# Function to stop process by port
stop_by_port() {
    local service_name=$1
    local port=$2

    local pids=$(lsof -ti:$port 2>/dev/null)

    if [ -n "$pids" ]; then
        print_info "Found process on port $port (PID: $pids)"
        kill -9 $pids 2>/dev/null
        print_success "Process on port $port killed"
    fi
}

# Stop backend
print_info "Stopping backend server..."
stop_by_pid_file "Backend" "$PROJECT_ROOT/backend.pid"
stop_by_port "Backend" $BACKEND_PORT

# Stop frontend
print_info "Stopping frontend server..."
stop_by_pid_file "Frontend" "$PROJECT_ROOT/frontend.pid"
stop_by_port "Frontend" $FRONTEND_PORT

# Deactivate virtual environment if active
if [ -n "$VIRTUAL_ENV" ]; then
    print_info "Deactivating virtual environment..."
    deactivate 2>/dev/null || true
fi

echo ""
print_success "PixelTrace V3 stopped successfully"
echo ""
echo -e "${BLUE}============================================================${NC}"
echo ""
