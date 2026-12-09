from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from src.config import HEADLESS, BROWSER_ARGS, USER_AGENT

STEALTH_JS = """
() => {
    Object.defineProperty(navigator, 'webdriver', {get: () => undefined});
    Object.defineProperty(navigator, 'plugins', {
        get: () => [
            {name: 'Chrome PDF Plugin', filename: 'internal-pdf-viewer', description: 'Portable Document Format'},
            {name: 'Chrome PDF Viewer', filename: 'mhjfbmdgcfjbbpaeojofohoefgiehjai', description: ''},
            {name: 'Native Client', filename: 'internal-nacl-plugin', description: ''},
        ]
    });
    Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']});
    window.chrome = {
        runtime: {
            onMessage: {addListener: () => {}},
            connect: () => {},
            sendMessage: () => {},
        },
        loadTimes: () => {},
        csi: () => {},
        app: {},
    };
    const originalQuery = window.navigator.permissions.query;
    window.navigator.permissions.query = (parameters) =>
        parameters.name === 'notifications'
            ? Promise.resolve({state: Notification.permission})
            : originalQuery(parameters);
    Object.defineProperty(screen, 'width', {get: () => 1440});
    Object.defineProperty(screen, 'height', {get: () => 900});
    Object.defineProperty(navigator, 'hardwareConcurrency', {get: () => 8});
    Object.defineProperty(navigator, 'deviceMemory', {get: () => 8});
    Object.defineProperty(navigator.connection || {}, 'effectiveType', {get: () => '4g'});
}
"""


async def new_context(playwright):
    browser: Browser = await playwright.chromium.launch(
        headless=HEADLESS,
        args=BROWSER_ARGS,
    )
    context: BrowserContext = await browser.new_context(
        user_agent=USER_AGENT,
        locale="en-US",
        timezone_id="America/New_York",
        viewport={"width": 1440, "height": 900},
    )
    await context.add_init_script(STEALTH_JS)
    return browser, context


async def new_page(context: BrowserContext) -> Page:
    page = await context.new_page()
    await page.set_extra_http_headers({
        "Accept-Language": "en-US,en;q=0.9",
        "DNT": "1",
        "Upgrade-Insecure-Requests": "1",
    })
    return page
