# Starce(=Star+Trace, compressed word)

starce (pronounced "stars") — A deterministic coding harness by StarTrace-AI.
Say less, do more. Built with Python, pydantic-ai, and a zero-trust tool sandbox.

## Quick Start

```bash
# 1. Install dependencies (we recommend uv)
uv sync

# 2. Set your API key (e.g., DeepSeek)
export DEEPSEEK_API_KEY="your-api-key"

# 3. Run the harness in your project
uv run starce
```

## Features (WIP)

* Zero-Trust Sandbox: Files are strictly bound to the working directory. Blind reads on large files are blocked.

* Defensive Loop: Features anti-chunking read limits, interactive command timeouts, and intelligent error truncation.

* Native Tooling: Integrates pydantic-ai with ultra-fast terminal rendering via rich.

* Say Less, Do More: Prompts engineered to eliminate AI chatter and force direct execution.