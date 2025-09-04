# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Development Commands

### Environment Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
make env  # Creates .env from .env.example
```

### Running the Server
```bash
# Development server with auto-reload
make dev

# Alternative method
./uvicorn_run.sh

# Manual uvicorn command
source .venv/bin/activate && uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Testing Endpoints
- Health check: `http://localhost:8000/health`
- API ping: `http://localhost:8000/api/ping`

### Stopping the Server
```bash
pkill -f "uvicorn app.main:app"
```

### Dependency Management
```bash
make freeze  # Update requirements.txt with current packages
```

## Project Architecture

This is a FastAPI-based REST API server with a clean layered architecture:

### Core Structure
- **app/main.py**: FastAPI app creation, middleware setup, router registration
- **app/api/**: Route definitions with `/api` prefix
- **app/services/**: Business logic and external API interactions  
- **app/models/**: Pydantic schemas for requests/responses
- **app/core/config.py**: Environment variables and configuration
- **app/utils/**: Shared utility functions

### Key Patterns
- All API routes are prefixed with `/api` via `app.include_router(api_router, prefix="/api")`
- Routes should be organized by feature (users.py, auth.py, etc.)
- Business logic belongs in services, not route handlers
- Configuration is managed through pydantic-settings in `app.core.config`

## Working Directory
Always run commands from the `/Users/minjunkoo/Desktop/dev/pickpoint/server` directory to ensure proper path resolution.