import asyncio
from playwright.async_api import Page


async def detect(page: Page) -> str:
    frames = page.frames
    for frame in frames:
        url = frame.url
        if "google.com/recaptcha" in url and "anchor" in url:
            return "recaptcha_v2"
        if "hcaptcha.com" in url:
            return "hcaptcha"
        if "challenges.cloudflare.com" in url:
            return "turnstile"
    return "none"


async def wait_for_captcha(page: Page, timeout_ms: int = 10_000) -> str:
    deadline = asyncio.get_event_loop().time() + timeout_ms / 1000
    while asyncio.get_event_loop().time() < deadline:
        captcha_type = await detect(page)
        if captcha_type != "none":
            return captcha_type
        await asyncio.sleep(0.5)
    return "none"
