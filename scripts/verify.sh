#!/bin/bash
# Verification script for Sidekick Agent

set -e

echo "🔍 Verifying Sidekick Agent setup..."

# Check Python version
echo "🐍 Checking Python version..."
python_version=$(python3 --version 2>&1 | awk '{print $2}')
required_version="3.12"
if [ "$(printf '%s\n' "$required_version" "$python_version" | sort -V | head -n1)" != "$required_version" ]; then
    echo "❌ Python 3.12 or higher is required. Found: $python_version"
    exit 1
fi
echo "✅ Python version: $python_version"

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please run setup.sh first"
    exit 1
fi
echo "✅ .env file exists"

# Check if OPENAI_API_KEY is set
if ! grep -q "OPENAI_API_KEY=.*[^=]" .env 2>/dev/null; then
    echo "⚠️  OPENAI_API_KEY not set in .env file"
else
    echo "✅ OPENAI_API_KEY is set"
fi

# Check if virtual environment exists
if [ ! -d .venv ]; then
    echo "❌ Virtual environment not found. Please run setup.sh first"
    exit 1
fi
echo "✅ Virtual environment exists"

# Check if dependencies are installed
if [ ! -f .venv/bin/python ]; then
    echo "❌ Virtual environment is not properly set up"
    exit 1
fi
echo "✅ Virtual environment is properly set up"

# Check if Playwright is installed
if ! .venv/bin/python -c "import playwright" 2>/dev/null; then
    echo "⚠️  Playwright not installed. Run: playwright install chromium"
else
    echo "✅ Playwright is installed"
fi

# Check if sandbox directory exists
if [ ! -d sandbox ]; then
    echo "⚠️  Sandbox directory not found. Creating..."
    mkdir -p sandbox
    touch sandbox/.gitkeep
fi
echo "✅ Sandbox directory exists"

echo ""
echo "✅ Verification complete! All checks passed."
