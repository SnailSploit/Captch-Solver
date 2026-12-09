import asyncio
from playwright.async_api import Page
from src.config import MAX_RETRIES, CHALLENGE_WAIT_TIMEOUT
from src.vision import solve_image_grid

CHECKBOX_FRAME_SEL = "iframe[src*='hcaptcha.com'][src*='checkbox']"
CHALLENGE_FRAME_SEL = "iframe[src*='hcaptcha.com'][src*='challenge']"
CHECKBOX_SEL = "#checkbox"
TASK_IMAGE_SEL = ".task-image img, .challenge-image img, .challenge img"
TASK_DESC_SEL = ".prompt-text, .challenge-instructions, .task-label"
IMAGE_TILE_SEL = ".task-image, .challenge-image"
SUBMIT_BTN_SEL = ".button-submit, .challenge-submit"
REFRESH_BTN_SEL = ".refresh.button, .challenge-refresh"


async def _get_token(page: Page) -> str:
    for frame in page.frames:
        try:
            token = await frame.evaluate(
                "document.querySelector('[name=h-captcha-response]')?.value || ''"
            )
            if token:
                return token
        except Exception:
            pass

    try:
        token = await page.evaluate(
            "document.querySelector('[name=h-captcha-response]')?.value || ''"
        )
        if token:
            return token
    except Exception:
        pass

    return ""


async def solve(page: Page) -> dict:
    checkbox_frame = None
    deadline = asyncio.get_event_loop().time() + CHALLENGE_WAIT_TIMEOUT / 1000
    while asyncio.get_event_loop().time() < deadline:
        for frame in page.frames:
            if "hcaptcha.com" in frame.url and "checkbox" in frame.url:
                checkbox_frame = frame
                break
        if checkbox_frame:
            break
        await asyncio.sleep(0.3)

    if not checkbox_frame:
        return {"success": False, "error": "No hCaptcha checkbox found"}

    try:
        await checkbox_frame.click(CHECKBOX_SEL, timeout=5000)
    except Exception as e:
        return {"success": False, "error": f"Click checkbox failed: {e}"}

    await asyncio.sleep(2.0)

    token = await _get_token(page)
    if token:
        return {"success": True, "token": token}

    challenge_frame = None
    deadline = asyncio.get_event_loop().time() + CHALLENGE_WAIT_TIMEOUT / 1000
    while asyncio.get_event_loop().time() < deadline:
        for frame in page.frames:
            if "hcaptcha.com" in frame.url and "challenge" in frame.url:
                challenge_frame = frame
                break
        if challenge_frame:
            break
        await asyncio.sleep(0.3)

    if not challenge_frame:
        return {"success": False, "error": "hCaptcha challenge frame not found"}

    await asyncio.sleep(1.5)

    for attempt in range(MAX_RETRIES):
        try:
            try:
                desc_el = await challenge_frame.wait_for_selector(TASK_DESC_SEL, timeout=8000)
                challenge_text = await desc_el.inner_text()
            except Exception:
                challenge_text = ""

            tiles = await challenge_frame.query_selector_all(IMAGE_TILE_SEL)
            if not tiles:
                await asyncio.sleep(1.0)
                continue

            count = len(tiles)
            rows = 3
            cols = 3 if count <= 9 else 4

            try:
                first_img = await challenge_frame.query_selector(TASK_IMAGE_SEL)
                if first_img:
                    task_bytes = await first_img.screenshot()
                else:
                    grid_el = await challenge_frame.query_selector(".challenge-grid, .task-grid, .challenge")
                    task_bytes = await grid_el.screenshot() if grid_el else None
            except Exception:
                task_bytes = None

            if not task_bytes:
                try:
                    await challenge_frame.click(REFRESH_BTN_SEL, timeout=3000)
                except Exception:
                    pass
                await asyncio.sleep(1.5)
                continue

            cells = await solve_image_grid(task_bytes, challenge_text, rows=rows, cols=cols)

            for idx in (cells or []):
                tile_idx = idx - 1
                if 0 <= tile_idx < len(tiles):
                    await tiles[tile_idx].click()
                    await asyncio.sleep(0.4)

            await asyncio.sleep(1.5)

            try:
                submit_btn = await challenge_frame.query_selector(SUBMIT_BTN_SEL)
                if submit_btn:
                    await submit_btn.click(timeout=3000)
            except Exception:
                pass

            await asyncio.sleep(2.5)

            token = await _get_token(page)
            if token:
                return {"success": True, "token": token}

            try:
                await challenge_frame.click(REFRESH_BTN_SEL, timeout=3000)
            except Exception:
                pass
            await asyncio.sleep(1.5)

        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                return {"success": False, "error": str(e)}
            await asyncio.sleep(1.5)

    return {"success": False, "error": "Max retries exceeded"}
