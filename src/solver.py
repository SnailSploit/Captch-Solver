import asyncio
from playwright.async_api import async_playwright
from src.config import PAGE_TIMEOUT, CAPTCHA_WAIT_TIMEOUT, SOLVE_TIMEOUT
from src.browser import new_context, new_page
from src.detector import wait_for_captcha
from src.solvers import recaptcha_v2, hcaptcha


async def solve_url(url: str, captcha_type: str | None = None) -> dict:
    async with async_playwright() as pw:
        browser, context = await new_context(pw)
        try:
            page = await new_page(context)
            await page.goto(url, timeout=PAGE_TIMEOUT, wait_until="domcontentloaded")
            await asyncio.sleep(1.5)

            if not captcha_type or captcha_type == "auto":
                captcha_type = await wait_for_captcha(page, CAPTCHA_WAIT_TIMEOUT)

            if captcha_type == "none":
                return {"success": False, "error": "No CAPTCHA detected", "captcha_type": "none"}

            result = await asyncio.wait_for(
                _solve(page, captcha_type),
                timeout=SOLVE_TIMEOUT / 1000,
            )
            result["captcha_type"] = captcha_type

            cookies = await context.cookies()
            result["cookies"] = {c["name"]: c["value"] for c in cookies}

            return result
        finally:
            await browser.close()


async def _solve(page, captcha_type: str) -> dict:
    if captcha_type == "recaptcha_v2":
        return await recaptcha_v2.solve(page)
    elif captcha_type == "hcaptcha":
        return await hcaptcha.solve(page)
    else:
        return {"success": False, "error": f"Unsupported CAPTCHA type: {captcha_type}"}
