import base64
import json
import re

from src.config import LLM_PROVIDER, LLM_API_KEY, LLM_BASE_URL, LLM_MODEL

# ── prompt builders ────────────────────────────────────────────────────────────

def _grid_prompt(challenge_text: str, rows: int, cols: int) -> str:
    total = rows * cols
    return (
        f"This is a reCAPTCHA image grid with {rows} rows and {cols} columns "
        f"({total} cells total, numbered 1-{total} left-to-right, top-to-bottom). "
        f"Challenge: '{challenge_text}'. "
        f"Return ONLY a JSON array of cell numbers (1-indexed) that contain the target object. "
        f"If none match, return []. Example: [1,4,7]"
    )

_TYPE_PROMPT = (
    "What type of CAPTCHA is visible? "
    "Reply with exactly one word: recaptcha_v2, hcaptcha, turnstile, or none"
)

# ── provider backends ──────────────────────────────────────────────────────────

async def _call_openai_compatible(image_bytes: bytes, prompt: str) -> str:
    from openai import AsyncOpenAI
    client = AsyncOpenAI(api_key=LLM_API_KEY, base_url=LLM_BASE_URL)
    b64 = base64.b64encode(image_bytes).decode()
    resp = await client.chat.completions.create(
        model=LLM_MODEL,
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
            {"type": "text", "text": prompt},
        ]}],
        max_tokens=100,
        temperature=0,
    )
    return resp.choices[0].message.content.strip()


async def _call_anthropic(image_bytes: bytes, prompt: str) -> str:
    try:
        import anthropic
    except ImportError:
        raise RuntimeError("anthropic package not installed — pip install anthropic")
    client = anthropic.AsyncAnthropic(api_key=LLM_API_KEY)
    b64 = base64.b64encode(image_bytes).decode()
    resp = await client.messages.create(
        model=LLM_MODEL,
        max_tokens=100,
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {
                "type": "base64",
                "media_type": "image/png",
                "data": b64,
            }},
            {"type": "text", "text": prompt},
        ]}],
    )
    return resp.content[0].text.strip()


async def _call_google(image_bytes: bytes, prompt: str) -> str:
    try:
        import google.generativeai as genai
        from PIL import Image
        import io
    except ImportError:
        raise RuntimeError(
            "google-generativeai and pillow not installed — "
            "pip install google-generativeai pillow"
        )
    genai.configure(api_key=LLM_API_KEY)
    model = genai.GenerativeModel(LLM_MODEL)
    img = Image.open(io.BytesIO(image_bytes))
    resp = await model.generate_content_async([prompt, img])
    return resp.text.strip()


async def _call_llm(image_bytes: bytes, prompt: str) -> str:
    if LLM_PROVIDER == "anthropic":
        return await _call_anthropic(image_bytes, prompt)
    elif LLM_PROVIDER == "google":
        return await _call_google(image_bytes, prompt)
    else:
        return await _call_openai_compatible(image_bytes, prompt)

# ── public API ─────────────────────────────────────────────────────────────────

async def solve_image_grid(
    image_bytes: bytes,
    challenge_text: str,
    rows: int = 3,
    cols: int = 3,
) -> list[int]:
    prompt = _grid_prompt(challenge_text, rows, cols)
    text = await _call_llm(image_bytes, prompt)
    match = re.search(r'\[.*?\]', text, re.DOTALL)
    if match:
        return json.loads(match.group())
    return []


async def classify_captcha_type_from_screenshot(image_bytes: bytes) -> str:
    return (await _call_llm(image_bytes, _TYPE_PROMPT)).lower()
