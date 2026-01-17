# Quick Start Guide

## For Docker Users

1. **Rebuild the container** (to get the new dependencies):
   ```bash
   docker-compose down
   docker-compose build
   docker-compose up
   ```

2. **Access at**: http://localhost:8502

## For Local Development

1. **Update dependencies**:
   ```bash
   # If using uv
   uv sync
   
   # Or if using pip
   pip install -e .
   ```

2. **Run the app**:
   ```bash
   uv run streamlit run src/sidekick_agent/app.py
   # or
   streamlit run src/sidekick_agent/app.py
   ```

## Recent Fix

Added missing dependencies:
- `beautifulsoup4>=4.13.4` - Required for Wikipedia tools
- `wikipedia>=1.4.0` - Wikipedia API wrapper

If you see errors about missing packages, make sure to rebuild/reinstall dependencies.
