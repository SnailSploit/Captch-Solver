import asyncio
from playwright.async_api import Page
from src.config import MAX_RETRIES, CHALLENGE_WAIT_TIMEOUT
from src.vision import solve_image_grid

CHECKBOX_IFRAME_SEL = "iframe[src*='google.com/recaptcha'][src*='anchor']"
BFRAME_SEL = "iframe[src*='google.com/recaptcha'][src*='bframe']"
ANCHOR_SEL = "#recaptcha-anchor"
CHALLENGE_TABLE_SEL = "table[class*='rc-imageselect-table']"
CHALLENGE_DESC_SEL = ".rc-imageselect-desc-no-canonical, .rc-imageselect-desc"
TILE_SEL = "td.rc-imageselect-tile"
VERIFY_BTN_SEL = "#recaptcha-verify-button"
RELOAD_BTN_SEL = "#recaptcha-reload-button"


async def _get_token(page: Page, bframe=None) -> str:
    try:
        token = await page.evaluate("grecaptcha.getResponse()")
        if token:
            return token
    except Exception:
        pass

    try:
        token = await page.evaluate(
            "document.querySelector('[name=g-recaptcha-response]')?.value || ''"
        )
        if token:
            return token
    except Exception:
        pass

    # Check anchor frame for token
    for frame in page.frames:
        if "google.com/recaptcha" in frame.url and "anchor" in frame.url:
            try:
                token = await frame.evaluate(
                    "document.querySelector('#recaptcha-token')?.value || ''"
                )
                if token:
                    return token
            except Exception:
                pass

    return ""


async def _detect_grid_size(bframe) -> tuple[int, int]:
    try:
        table_class = await bframe.evaluate(
            "document.querySelector('table')?.className || ''"
        )
        if "33" in table_class:
            return 3, 3
        if "44" in table_class:
            return 4, 4
    except Exception:
        pass
    return 3, 3


async def solve(page: Page) -> dict:
    checkbox_frame = None
    for frame in page.frames:
        if "google.com/recaptcha" in frame.url and "anchor" in frame.url:
            checkbox_frame = frame
            break

    if not checkbox_frame:
        return {"success": False, "error": "No reCAPTCHA checkbox found"}

    try:
        await checkbox_frame.click(ANCHOR_SEL, timeout=5000)
    except Exception as e:
        return {"success": False, "error": f"Click checkbox failed: {e}"}

    await asyncio.sleep(2.0)

    token = await _get_token(page)
    if token:
        return {"success": True, "token": token}

    bframe = None
    deadline = asyncio.get_event_loop().time() + CHALLENGE_WAIT_TIMEOUT / 1000
    while asyncio.get_event_loop().time() < deadline:
        for frame in page.frames:
            if "google.com/recaptcha" in frame.url and "bframe" in frame.url:
                bframe = frame
                break
        if bframe:
            break
        await asyncio.sleep(0.3)

    if not bframe:
        return {"success": False, "error": "bframe not found"}

    await asyncio.sleep(1.5)

    rows, cols = await _detect_grid_size(bframe)

    for attempt in range(MAX_RETRIES):
        try:
            desc_el = await bframe.wait_for_selector(CHALLENGE_DESC_SEL, timeout=8000)
            challenge_text = await desc_el.inner_text()

            table = await bframe.wait_for_selector(CHALLENGE_TABLE_SEL, timeout=8000)
            img_bytes = await table.screenshot()

            cells = await solve_image_grid(img_bytes, challenge_text, rows=rows, cols=cols)

            if not cells:
                await bframe.click(VERIFY_BTN_SEL, timeout=3000)
                await asyncio.sleep(2.0)
                token = await _get_token(page, bframe)
                if token:
                    return {"success": True, "token": token}
                try:
                    await bframe.click(RELOAD_BTN_SEL, timeout=3000)
                except Exception:
                    pass
                await asyncio.sleep(1.5)
                rows, cols = await _detect_grid_size(bframe)
                continue

            tiles = await bframe.query_selector_all(TILE_SEL)
            for idx in cells:
                tile_idx = idx - 1
                if 0 <= tile_idx < len(tiles):
                    await tiles[tile_idx].click()
                    await asyncio.sleep(0.5)

            await asyncio.sleep(2.0)

            try:
                await bframe.click(VERIFY_BTN_SEL, timeout=3000)
            except Exception:
                pass

            await asyncio.sleep(2.5)

            token = await _get_token(page, bframe)
            if token:
                return {"success": True, "token": token}

            rows, cols = await _detect_grid_size(bframe)
            await asyncio.sleep(1.0)

        except Exception as e:
            if attempt == MAX_RETRIES - 1:
                return {"success": False, "error": str(e)}
            await asyncio.sleep(1.5)

    return {"success": False, "error": "Max retries exceeded"}
