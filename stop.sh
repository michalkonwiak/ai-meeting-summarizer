#!/usr/bin/env bash
set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

stop_backend() {
    print_info "Stopping backend..."

    if [ -f backend.pid ]; then
        PID=$(cat backend.pid)
        if ps -p $PID > /dev/null 2>&1; then
            kill $PID 2>/dev/null || true
            sleep 2
            if ps -p $PID > /dev/null 2>&1; then
                kill -9 $PID 2>/dev/null || true
            fi
            rm backend.pid
            print_success "Backend stopped"
        else
            print_warning "Backend was not running"
            rm backend.pid
        fi
    else
        BACKEND_PID=$(lsof -ti:8000 2>/dev/null || true)
        if [ ! -z "$BACKEND_PID" ]; then
            kill $BACKEND_PID 2>/dev/null || true
            print_success "Backend stopped (found by port)"
        else
            print_warning "Backend PID file not found"
        fi
    fi
}

stop_frontend() {
    print_info "Stopping frontend..."

    if [ -f frontend.pid ]; then
        PID=$(cat frontend.pid)
        if ps -p $PID > /dev/null 2>&1; then
            kill $PID 2>/dev/null || true
            sleep 2
            if ps -p $PID > /dev/null 2>&1; then
                kill -9 $PID 2>/dev/null || true
            fi
            rm frontend.pid
            print_success "Frontend stopped"
        else
            print_warning "Frontend was not running"
            rm frontend.pid
        fi
    else
        FRONTEND_PID=$(lsof -ti:3000 2>/dev/null || true)
        if [ ! -z "$FRONTEND_PID" ]; then
            kill $FRONTEND_PID 2>/dev/null || true
            print_success "Frontend stopped (found by port)"
        else
            print_warning "Frontend PID file not found"
        fi
    fi
}

stop_ollama() {
    echo ""
    read -p "$(echo -e ${YELLOW}Do you want to stop Ollama? [y/N]:${NC} )" -n 1 -r
    echo ""

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Stopping Ollama..."
        if [ -f ollama.pid ]; then
            PID=$(cat ollama.pid)
            if ps -p $PID > /dev/null 2>&1; then
                kill $PID 2>/dev/null || true
                sleep 2
                if ps -p $PID > /dev/null 2>&1; then
                    kill -9 $PID 2>/dev/null || true
                fi
            fi
            rm ollama.pid
            print_success "Ollama stopped"
        else
            # Try to stop ollama via its own command
            if command -v ollama >/dev/null 2>&1; then
                pkill -f "ollama serve" 2>/dev/null && print_success "Ollama stopped" || print_warning "Ollama was not running"
            else
                print_warning "Ollama PID file not found"
            fi
        fi
    else
        print_info "Ollama left running"
    fi
}

stop_redis() {
    echo ""
    read -p "$(echo -e ${YELLOW}Do you want to stop Redis? [y/N]:${NC} )" -n 1 -r
    echo ""

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Stopping Redis..."
        if docker ps | grep -q redis; then
            docker stop redis >/dev/null 2>&1
            print_success "Redis stopped"
        else
            print_warning "Redis container not running"
        fi
    else
        print_info "Redis left running"
    fi
}

cleanup_logs() {
    echo ""
    read -p "$(echo -e ${YELLOW}Do you want to remove log files? [y/N]:${NC} )" -n 1 -r
    echo ""

    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Removing log files..."
        rm -f backend.log frontend.log ollama.log
        print_success "Log files removed"
    else
        print_info "Log files kept"
    fi
}

show_status() {
    echo ""
    echo -e "${GREEN}  All services stopped!${NC}"
    echo ""
    echo -e "  ${BLUE}To start again:${NC}"
    echo -e "    ./start.sh"
    echo ""
    echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
}

main() {
    stop_backend
    stop_frontend
    stop_ollama
    stop_redis
    cleanup_logs
    show_status
}

main
