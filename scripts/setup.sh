#!/bin/bash
# Setup script for Sidekick Agent

set -e

echo "🚀 Setting up Sidekick Agent..."

# Check if uv is installed
if ! command -v uv &> /dev/null; then
    echo "📦 Installing uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.cargo/bin:$PATH"
fi

# Create virtual environment
echo "📦 Creating virtual environment..."
uv venv

# Activate virtual environment
echo "🔌 Activating virtual environment..."
source .venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
uv sync

# Install Playwright browsers
echo "🌐 Installing Playwright browsers..."
playwright install chromium
playwright install-deps chromium

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "📝 Creating .env file from template..."
    cp .env.example .env
    echo "⚠️  Please edit .env and add your OPENAI_API_KEY"
else
    echo "✅ .env file already exists"
fi

# Create sandbox directory if it doesn't exist
if [ ! -d sandbox ]; then
    echo "📁 Creating sandbox directory..."
    mkdir -p sandbox
    touch sandbox/.gitkeep
fi

echo "✅ Setup complete!"
echo ""
echo "To run the application:"
echo "  uv run streamlit run src/sidekick_agent/app.py"
echo ""
echo "Or use Docker:"
echo "  docker-compose up --build"
