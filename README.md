# 🤖 Sidekick Agent

A production-ready LangGraph-powered personal AI co-worker that works with you inside your browser. This agent can browse the web, run Python code, search Wikipedia, manage files, and much more!

Built as **Project 6** from "The Complete Agent & MCP Course" - your own version of OpenAI's Operator Agent.

## ✨ Features

- **LangGraph-Powered**: Uses LangGraph for sophisticated agent orchestration
- **Multi-Tool Capabilities**: 
  - Web browsing with Playwright
  - Python code execution
  - Wikipedia search
  - File management
  - Web search (with Serper API)
  - Push notifications (with Pushover)
- **Streamlit UI**: Beautiful, modern web interface
- **Docker Support**: Fully containerized for easy deployment
- **Production Ready**: Includes health checks, error handling, and best practices
- **TDD Tests**: Comprehensive test suite included

## 📋 Prerequisites

- Python 3.12 or higher
- [uv](https://github.com/astral-sh/uv) package manager (recommended) or pip
- Docker and Docker Compose (for containerized deployment)
- OpenAI API key ([get one here](https://platform.openai.com/api-keys))
- Optional: 
  - Serper API key for web search ([get one here](https://serper.dev/))
  - Pushover account for notifications ([sign up here](https://pushover.net/))

## 🚀 Quick Start

### Option 1: Using Docker (Recommended)

1. **Clone or navigate to the project directory:**
   ```bash
   cd sidekick-agent
   ```

2. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

3. **Build and run with Docker Compose:**
   ```bash
   docker-compose up --build
   ```

4. **Access the application:**
   - Open your browser to `http://localhost:8502` (default port, configurable via STREAMLIT_PORT)

### Option 2: Local Development

1. **Install uv (if not already installed):**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

2. **Navigate to project directory:**
   ```bash
   cd sidekick-agent
   ```

3. **Create and activate virtual environment:**
   ```bash
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

4. **Install dependencies:**
   ```bash
   uv sync
   ```

5. **Install Playwright browsers:**
   ```bash
   playwright install chromium
   playwright install-deps chromium
   ```

6. **Create environment file:**
   ```bash
   cp .env.example .env
   # Edit .env and add your OPENAI_API_KEY
   ```

7. **Run the application:**
   ```bash
   uv run streamlit run src/sidekick_agent/app.py
   ```

8. **Access the application:**
   - Open your browser to `http://localhost:8501` (or the port specified in your environment)

## 📁 Project Structure

```
sidekick-agent/
├── src/
│   └── sidekick_agent/
│       ├── __init__.py
│       ├── app.py              # Streamlit UI application
│       ├── sidekick.py          # Core agent implementation
│       └── sidekick_tools.py    # Tools for the agent
├── tests/                       # Test suite
├── sandbox/                     # Sandbox directory for file operations
├── scripts/                     # Utility scripts
├── Dockerfile                   # Docker image definition
├── docker-compose.yml           # Docker Compose configuration
├── pyproject.toml               # Python project configuration (uv)
├── pytest.ini                  # Pytest configuration
├── .env.example                # Environment variables template
├── .gitignore                  # Git ignore rules
└── README.md                   # This file
```

## ⚙️ Configuration

### Environment Variables

Create a `.env` file in the project root with the following variables:

```bash
# Required
OPENAI_API_KEY=your_openai_api_key_here

# Optional: OpenAI Model (default: gpt-4o-mini)
OPENAI_MODEL=gpt-4o-mini

# Optional: Playwright headless mode
PLAYWRIGHT_HEADLESS=true

# Optional: Google Serper API Key for web search
SERPER_API_KEY=your_serper_api_key_here

# Optional: Pushover credentials for notifications
PUSHOVER_TOKEN=your_pushover_token_here
PUSHOVER_USER=your_pushover_user_here

# Optional: Streamlit port
STREAMLIT_PORT=8501
```

### Sandbox Directory

The `sandbox/` directory is used for file operations. Files created by the agent will be stored here. Make sure this directory exists and is writable.

## 🐳 Docker Commands

### Build the image:
```bash
docker-compose build
```

### Run the container:
```bash
docker-compose up
```

### Run in detached mode:
```bash
docker-compose up -d
```

### View logs:
```bash
docker-compose logs -f
```

### Stop the container:
```bash
docker-compose down
```

### Rebuild after code changes:
```bash
docker-compose up --build
```

## 🛠️ Development

### Using uv (Recommended)

```bash
# Install dependencies
uv sync

# Install dev dependencies
uv sync --dev

# Run the app
uv run streamlit run src/sidekick_agent/app.py

# Run tests
uv run pytest

# Format code
uv run black src/ tests/

# Lint code
uv run ruff check src/ tests/
```

### Using pip (Alternative)

```bash
# Install dependencies
pip install -e .

# Install Playwright browsers
playwright install chromium

# Run the app
streamlit run src/sidekick_agent/app.py

# Run tests
pytest
```

## 🧪 Testing

The project includes comprehensive tests:

```bash
# Run all tests
uv run pytest

# Run with coverage
uv run pytest --cov=src/sidekick_agent --cov-report=html

# Run specific test file
uv run pytest tests/test_sidekick.py

# Run with verbose output
uv run pytest -v
```

## 📝 How It Works

1. **Initialization**: The Sidekick agent loads all available tools (browser, Python REPL, file management, etc.)
2. **Graph Building**: Creates a LangGraph state graph with worker, tools, and evaluator nodes
3. **User Interaction**: Users submit requests with optional success criteria
4. **Agent Processing**: 
   - Worker node processes the request and uses tools as needed
   - Tools node executes tool calls (browser, Python, file operations, etc.)
   - Evaluator node checks if success criteria are met
   - Loop continues until criteria are met or user input is needed
5. **Response**: The agent returns results and evaluator feedback

## 🔒 Security Best Practices

- Never commit your `.env` file to version control
- Keep your OpenAI API key secure and rotate it regularly
- Use environment variables for all sensitive data
- Review the `.gitignore` file to ensure sensitive files are excluded
- The sandbox directory is isolated for file operations

## 🐛 Troubleshooting

### Issue: "OPENAI_API_KEY not set"
**Solution**: Make sure you've created a `.env` file with your API key:
```bash
cp .env.example .env
# Edit .env and add your key
```

### Issue: Playwright browser not found
**Solution**: Install Playwright browsers:
```bash
playwright install chromium
playwright install-deps chromium
```

### Issue: Docker build fails
**Solution**: 
- Make sure Docker is running
- Check that you have enough disk space
- Try rebuilding: `docker-compose build --no-cache`

### Issue: Port already in use
**Solution**: Change the port in `docker-compose.yml` or `.env`:
```yaml
ports:
  - "8502:8501"  # Use port 8502 instead
```

### Issue: Browser crashes in Docker
**Solution**: The Dockerfile includes all necessary dependencies. If issues persist, check the logs:
```bash
docker-compose logs -f
```

## 📚 API Costs

This application uses OpenAI's API, which incurs costs based on usage:
- **gpt-4o-mini**: ~$0.15 per 1M input tokens, ~$0.60 per 1M output tokens
- **gpt-4o**: ~$2.50 per 1M input tokens, ~$10 per 1M output tokens

Monitor your usage at [OpenAI's usage dashboard](https://platform.openai.com/usage).

## 🤝 Contributing

This is a project from "The Complete Agent & MCP Course", but suggestions and improvements are welcome!

## 📄 License

This project is part of "The Complete Agent & MCP Course" educational content.

## 🙏 Acknowledgments

- Built as part of Project 6 from "The Complete Agent & MCP Course"
- Uses LangGraph for agent orchestration
- OpenAI's API for AI capabilities
- Streamlit for the web interface
- uv for fast Python package management
- Playwright for browser automation

## 📞 Support

For issues or questions:
1. Check the troubleshooting section above
2. Review the course materials
3. Check OpenAI's API documentation
4. Check LangGraph documentation

---

**Happy coding with your Sidekick! 🚀**
