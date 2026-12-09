import os
from dotenv import load_dotenv
load_dotenv()

# LLM provider: openai_compatible | anthropic | google
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "openai_compatible")

# Provider-agnostic key/url/model — take new vars first, fall back to legacy OPENROUTER_* names
LLM_API_KEY = os.environ.get("LLM_API_KEY") or os.environ.get("OPENROUTER_API_KEY", "")
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", "https://openrouter.ai/api/v1")
LLM_MODEL    = os.environ.get("LLM_MODEL") or os.environ.get("VISION_MODEL", "google/gemini-flash-1.5")

# Legacy aliases (still work)
OPENROUTER_API_KEY = LLM_API_KEY
VISION_MODEL       = LLM_MODEL

# Browser / solver behaviour
HEADLESS           = os.environ.get("HEADLESS", "true").lower() == "true"
MAX_RETRIES        = int(os.environ.get("MAX_RETRIES", "3"))
LOG_LEVEL          = os.environ.get("LOG_LEVEL", "info")

# Timeouts (ms)
PAGE_TIMEOUT             = 30_000
CAPTCHA_WAIT_TIMEOUT     = 10_000
CHALLENGE_WAIT_TIMEOUT   = 8_000
SOLVE_TIMEOUT            = 60_000

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

BROWSER_ARGS = [
    "--disable-blink-features=AutomationControlled",
    "--no-sandbox",
    "--disable-dev-shm-usage",
    "--disable-gpu",
    "--window-size=1440,900",
    "--disable-extensions",
    "--disable-plugins-discovery",
    "--disable-web-security",
]
