#!/usr/bin/env bash
set -euo pipefail

readonly CONTAINER_NAME="ai-meeting-redis"
readonly REDIS_IMAGE="redis:7-alpine"
readonly OLLAMA_MODEL="llama3.1:8b"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# ── Output helpers ───────────────────────────────────────────────────────────

print_info()    { printf "${BLUE}i${NC} %s\n" "$1"; }
print_success() { printf "${GREEN}+${NC} %s\n" "$1"; }
print_warning() { printf "${YELLOW}!${NC} %s\n" "$1"; }
print_error()   { printf "${RED}x${NC} %s\n" "$1"; }

command_exists() { command -v "$1" >/dev/null 2>&1; }

check_dependencies() {
    print_info "Checking dependencies..."

    local missing_deps=0

    if ! command_exists python3; then
        print_error "Python 3 not found. Please install Python 3.12+"
        missing_deps=1
    else
        print_success "Python $(python3 --version | cut -d' ' -f2) found"
    fi

    if ! command_exists node; then
        print_error "Node.js not found. Please install Node.js 20+"
        missing_deps=1
    else
        print_success "Node.js $(node --version) found"
    fi

    if ! command_exists docker; then
        print_warning "Docker not found. Redis will need to be started manually"
    else
        print_success "Docker $(docker --version | cut -d' ' -f3 | tr -d ',') found"
    fi

    if ! command_exists uv; then
        print_error "uv not found. Install with: curl -LsSf https://astral.sh/uv/install.sh | sh"
        missing_deps=1
    else
        print_success "uv found"
    fi

    if ! command_exists ffmpeg; then
        print_error "ffmpeg not found. Install with: sudo apt install ffmpeg"
        missing_deps=1
    else
        print_success "ffmpeg found"
    fi

    if ! command_exists ollama; then
        print_error "Ollama not found. Install from: https://ollama.ai"
        missing_deps=1
    else
        print_success "Ollama found"
    fi

    if [[ $missing_deps -eq 1 ]]; then
        print_error "Missing required dependencies. Please install them first."
        exit 1
    fi

    echo ""
}

check_env_files() {
    print_info "Checking environment files..."

    if [[ ! -f "backend/.env" ]]; then
        print_warning "backend/.env not found. Creating from example..."
        cp backend/.env.example backend/.env
        print_warning "Review backend/.env to adjust Whisper/Ollama settings if needed."
    else
        print_success "backend/.env found"
    fi

    if [[ ! -f "frontend/.env.local" ]]; then
        print_info "Creating frontend/.env.local..."
        echo "NEXT_PUBLIC_API_URL=http://localhost:8000" > frontend/.env.local
        print_success "frontend/.env.local created"
    else
        print_success "frontend/.env.local found"
    fi

    echo ""
}

start_redis() {
    print_info "Starting Redis..."

    if docker ps --format '{{.Names}}' 2>/dev/null | grep -qx "${CONTAINER_NAME}"; then
        print_success "Redis is already running"
        return 0
    fi

    if docker ps -a --format '{{.Names}}' 2>/dev/null | grep -qx "${CONTAINER_NAME}"; then
        print_info "Starting existing Redis container..."
        docker start "${CONTAINER_NAME}" >/dev/null 2>&1
        print_success "Redis started"
        return 0
    fi

    if command_exists docker; then
        print_info "Creating new Redis container..."
        docker run -d -p 6379:6379 --name "${CONTAINER_NAME}" "${REDIS_IMAGE}" >/dev/null 2>&1
        sleep 2
        print_success "Redis started on port 6379"
    else
        print_warning "Docker not found. Please start Redis manually"
        print_info "Install Redis: https://redis.io/download"
        read -rp "Press Enter when Redis is running..."
    fi

    echo ""
}

start_ollama() {
    print_info "Checking Ollama..."

    if curl -sf http://localhost:11434/api/tags >/dev/null 2>&1; then
        print_success "Ollama is already running"
    else
        print_info "Starting Ollama..."
        nohup ollama serve > ollama.log 2>&1 &
        local ollama_pid=$!
        echo "${ollama_pid}" > ollama.pid

        local ready=false
        for _ in $(seq 1 15); do
            if curl -sf http://localhost:11434/api/tags >/dev/null 2>&1; then
                print_success "Ollama started on http://localhost:11434"
                ready=true
                break
            fi
            sleep 1
        done

        if [[ "${ready}" != "true" ]]; then
            print_error "Ollama failed to start. Check ollama.log for errors"
            exit 1
        fi
    fi

    # Check if the required model is available
    if ollama list 2>/dev/null | grep -q "${OLLAMA_MODEL}"; then
        print_success "Ollama model '${OLLAMA_MODEL}' is available"
    else
        print_warning "Model '${OLLAMA_MODEL}' not found. Pulling now (this may take a while)..."
        ollama pull "${OLLAMA_MODEL}"
        print_success "Model '${OLLAMA_MODEL}' pulled successfully"
    fi

    echo ""
}

setup_backend() {
    print_info "Setting up backend..."

    pushd backend >/dev/null

    if [[ ! -d ".venv" ]]; then
        print_info "Creating virtual environment..."
        uv venv
        print_success "Virtual environment created"
    fi

    print_info "Installing dependencies..."
    uv pip install -e ".[dev]" >/dev/null 2>&1
    print_success "Backend dependencies installed"

    popd >/dev/null
    echo ""
}

start_backend() {
    print_info "Starting backend server..."

    pushd backend >/dev/null
    nohup uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 > ../backend.log 2>&1 &
    echo $! > ../backend.pid
    popd >/dev/null

    print_info "Waiting for backend to start..."
    for _ in $(seq 1 30); do
        if curl -sf http://localhost:8000/health >/dev/null 2>&1; then
            print_success "Backend started on http://localhost:8000"
            return 0
        fi
        sleep 1
    done

    print_error "Backend failed to start. Check backend.log for errors"
    exit 1
}

setup_frontend() {
    print_info "Setting up frontend..."

    pushd frontend >/dev/null

    if [[ ! -d "node_modules" ]]; then
        print_info "Installing dependencies..."
        npm install >/dev/null 2>&1
        print_success "Frontend dependencies installed"
    else
        print_success "Frontend dependencies already installed"
    fi

    popd >/dev/null
    echo ""
}

start_frontend() {
    print_info "Starting frontend server..."

    pushd frontend >/dev/null
    nohup npm run dev > ../frontend.log 2>&1 &
    echo $! > ../frontend.pid
    popd >/dev/null

    print_info "Waiting for frontend to start..."
    for _ in $(seq 1 60); do
        if curl -sf http://localhost:3000 >/dev/null 2>&1; then
            print_success "Frontend started on http://localhost:3000"
            return 0
        fi
        sleep 1
    done

    print_error "Frontend failed to start. Check frontend.log for errors"
    exit 1
}

show_status() {
    echo ""
    printf "${GREEN}  Application is running!${NC}\n"
    echo ""
    printf "  ${BLUE}Frontend:${NC}     http://localhost:3000\n"
    printf "  ${BLUE}Backend API:${NC}  http://localhost:8000\n"
    printf "  ${BLUE}API Docs:${NC}     http://localhost:8000/docs\n"
    printf "  ${BLUE}Ollama:${NC}       http://localhost:11434\n"
    echo ""
    printf "  ${YELLOW}Logs:${NC}\n"
    printf "    Backend:  tail -f backend.log\n"
    printf "    Frontend: tail -f frontend.log\n"
    printf "    Ollama:   tail -f ollama.log\n"
    echo ""
    printf "  ${YELLOW}To stop:${NC}\n"
    printf "    ./stop.sh\n"
    echo ""
}

cleanup() {
    for pidfile in backend.pid frontend.pid; do
        if [[ -f "${pidfile}" ]]; then
            kill "$(cat "${pidfile}")" 2>/dev/null || true
            rm -f "${pidfile}"
        fi
    done
}

main() {
    for pidfile in backend.pid frontend.pid; do
        if [[ -f "${pidfile}" ]]; then
            local old_pid
            old_pid=$(cat "${pidfile}")
            if ! kill -0 "${old_pid}" 2>/dev/null; then
                rm -f "${pidfile}"
            fi
        fi
    done

    check_dependencies
    check_env_files
    start_redis
    start_ollama
    setup_backend
    setup_frontend
    start_backend
    start_frontend
    show_status

    print_info "Press Ctrl+C to stop all services"

    trap cleanup EXIT

    while true; do
        sleep 1
    done
}

main
