#!/bin/bash

##############################################################################
# PixelTrace Stop Script
#
# This script gracefully stops both backend and frontend servers
##############################################################################

# Color codes
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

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

echo ""
echo "============================================================"
echo "           Stopping PixelTrace Servers"
echo "============================================================"
echo ""

# Kill backend
if [ -f "$PROJECT_ROOT/backend.pid" ]; then
    BACKEND_PID=$(cat "$PROJECT_ROOT/backend.pid")
    if kill -0 $BACKEND_PID 2>/dev/null; then
        print_info "Stopping backend (PID: $BACKEND_PID)..."
        kill $BACKEND_PID 2>/dev/null || true
        rm "$PROJECT_ROOT/backend.pid"
        print_success "Backend stopped"
    else
        print_warning "Backend process not running"
        rm "$PROJECT_ROOT/backend.pid"
    fi
else
    print_info "No backend PID file found"
fi

# Kill frontend
if [ -f "$PROJECT_ROOT/frontend.pid" ]; then
    FRONTEND_PID=$(cat "$PROJECT_ROOT/frontend.pid")
    if kill -0 $FRONTEND_PID 2>/dev/null; then
        print_info "Stopping frontend (PID: $FRONTEND_PID)..."
        kill $FRONTEND_PID 2>/dev/null || true
        rm "$PROJECT_ROOT/frontend.pid"
        print_success "Frontend stopped"
    else
        print_warning "Frontend process not running"
        rm "$PROJECT_ROOT/frontend.pid"
    fi
else
    print_info "No frontend PID file found"
fi

# Kill any remaining processes on ports 5001 and 8000
print_info "Checking for any remaining processes on ports 5001 and 8000..."
for port in 5001 8000; do
    pids=$(lsof -ti:$port 2>/dev/null)
    if [ -n "$pids" ]; then
        print_warning "Found process(es) on port $port: $pids"
        echo "$pids" | xargs kill -9 2>/dev/null || true
        print_success "Port $port cleared"
    fi
done

echo ""
print_success "All PixelTrace servers stopped successfully"
echo ""
