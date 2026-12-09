# captcha-solver

![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688)
![Playwright](https://img.shields.io/badge/Playwright-1.44-2EAD33)
![Docker](https://img.shields.io/badge/Docker-ready-2496ED)

LLM-powered CAPTCHA solving service. Supports reCAPTCHA v2, hCaptcha, and Cloudflare Turnstile.
Vision requests route through any OpenAI-compatible endpoint, Anthropic, or Google Generative AI —
switch providers with a single environment variable.

## Architecture

```mermaid
flowchart TD
    Client -->|POST /solve| API[FastAPI :8766]
    API --> Solver[solver.py\nauto-detect + dispatch]
    Solver --> Browser[Playwright\nstealth context]
    Browser --> Target[Target URL]
    Solver --> Vision[vision.py\nLLM dispatcher]
    Vision -->|openai_compatible| OAI[OpenRouter / OpenAI / Ollama]
    Vision -->|anthropic| ANT[Claude API]
    Vision -->|google| GGL[Gemini API]
    API -->|token / cookies| Client
```

## Quick Start

### Python (local)

```bash
cp .env.example .env
# edit .env — set LLM_API_KEY at minimum

pip install -r requirements.txt
playwright install chromium

uvicorn src.api:app --port 8766
```

### Docker

```bash
cp .env.example .env
# edit .env

docker compose up -d
```

Health check: `curl http://localhost:8766/health`

## API

### `POST /solve`

Solve a CAPTCHA on the given URL.

**Request**
```json
{
  "url": "https://example.com/page-with-captcha",
  "captcha_type": "auto"
}
```

| Field | Type | Default | Description |
|---|---|---|---|
| `url` | string | required | Full URL of the page containing the CAPTCHA |
| `captcha_type` | string | `"auto"` | `recaptcha_v2`, `hcaptcha`, `turnstile`, or `auto` |

**Response**
```json
{
  "success": true,
  "token": "03AFcWeA...",
  "captcha_type": "recaptcha_v2",
  "cookies": null,
  "error": null
}
```

**Error response**
```json
{
  "success": false,
  "token": null,
  "captcha_type": null,
  "cookies": null,
  "error": "Max retries exceeded"
}
```

HTTP status codes: `200` (solved or graceful failure in `success: false`), `504` (timeout), `500` (unexpected error).

### `GET /health`

```json
{"status": "ok"}
```

## LLM Provider Configuration

| `LLM_PROVIDER` | `LLM_API_KEY` | `LLM_BASE_URL` | Example model |
|---|---|---|---|
| `openai_compatible` | OpenRouter key | `https://openrouter.ai/api/v1` | `google/gemini-flash-1.5` |
| `openai_compatible` | OpenAI key | `https://api.openai.com/v1` | `gpt-4o` |
| `openai_compatible` | Azure key | `https://<resource>.openai.azure.com/...` | `gpt-4o` |
| `openai_compatible` | *(none)* | `http://localhost:11434/v1` | `llava` |
| `anthropic` | Anthropic key | *(unused)* | `claude-3-haiku-20240307` |
| `google` | Google AI key | *(unused)* | `gemini-1.5-flash` |

**OpenRouter** is the default and recommended option — single key, 200+ models, pay-per-token.

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `LLM_PROVIDER` | `openai_compatible` | Vision provider: `openai_compatible`, `anthropic`, `google` |
| `LLM_API_KEY` | | API key for the chosen provider |
| `LLM_BASE_URL` | `https://openrouter.ai/api/v1` | Base URL (openai_compatible only) |
| `LLM_MODEL` | `google/gemini-flash-1.5` | Vision model identifier |
| `HEADLESS` | `true` | Run browser headlessly |
| `MAX_RETRIES` | `3` | CAPTCHA solve retry limit |
| `CHALLENGE_WAIT_TIMEOUT` | `15000` | ms to wait for challenge frame |
| `PORT` | `8766` | Service port |
| `LOG_LEVEL` | `info` | Uvicorn log level |

## Project Structure

```
captcha-solver/
├── src/
│   ├── api.py          # FastAPI routes
│   ├── config.py       # Env-based config
│   ├── browser.py      # Playwright stealth context
│   ├── detector.py     # CAPTCHA type auto-detection
│   ├── solver.py       # Dispatch entry point
│   ├── vision.py       # LLM-agnostic vision module
│   └── solvers/
│       ├── recaptcha_v2.py
│       └── hcaptcha.py
├── docs/
│   └── screenshots/    # UI screenshots (auto-generated)
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── .env.example
└── README.md
```

## Notes

- Screenshots of CAPTCHA grids are captured at solve time by Playwright and sent to the LLM.
  No images are persisted to disk.
- The browser context uses stealth JS to mask headless signals (`navigator.webdriver`, etc.).
- Port 8766 is used by default to avoid conflicts with common local dev services.
- For high-volume use, run multiple containers behind a load balancer; each instance is stateless.
