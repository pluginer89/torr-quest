import os
import asyncio
import logging
import cloudscraper
from constants.headers import HEADER_AIO

HTTP_PROXY = os.environ.get("HTTP_PROXY", None)

_pw_instance = None
_pw_browser = None
_pw_lock = asyncio.Lock()


async def _playwright_browser():
    global _pw_instance, _pw_browser
    if _pw_browser is None:
        async with _pw_lock:
            if _pw_browser is None:
                from playwright.async_api import async_playwright
                _pw_instance = await async_playwright().start()
                _pw_browser = await _pw_instance.chromium.launch(
                    headless=True,
                    args=[
                        "--no-sandbox",
                        "--disable-blink-features=AutomationControlled",
                    ],
                )
    return _pw_browser


async def _fetch_via_playwright(url):
    try:
        browser = await _playwright_browser()
        ctx = await browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            locale="en-US",
            timezone_id="America/New_York",
        )
        page = await ctx.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await page.wait_for_timeout(3000)
            return await page.content()
        finally:
            await page.close()
            await ctx.close()
    except Exception as e:
        logging.warning(f"Playwright fetch failed for {url}: {e}")
        return None


class CloudflareScraper:
    def __init__(self):
        self._scraper = cloudscraper.create_scraper(
            browser={
                "browser": "chrome",
                "platform": "windows",
                "mobile": False,
            }
        )

    async def get_text(self, url, headers=None, encoding=None):
        html = await self._via_cloudscraper(url, headers, encoding)
        if html is not None:
            return html
        return await _fetch_via_playwright(url)

    async def _via_cloudscraper(self, url, headers=None, encoding=None):
        loop = asyncio.get_running_loop()
        try:
            proxies = None
            if HTTP_PROXY:
                proxies = {"http": HTTP_PROXY, "https": HTTP_PROXY}
            resp = await loop.run_in_executor(
                None,
                lambda: self._scraper.get(
                    url,
                    headers=headers or HEADER_AIO,
                    proxies=proxies,
                    timeout=15,
                ),
            )
            text = resp.content.decode(encoding) if encoding else resp.text
            if self._looks_like_challenge(text):
                return None
            return text
        except Exception:
            return None

    @staticmethod
    def _looks_like_challenge(text):
        if not text or len(text) < 500:
            return True
        # Not "challenge-platform": Cloudflare injects that beacon script into
        # every page it proxies, including normal, unchallenged ones.
        triggers = [
            "<title>Just a moment",
            "cf_chl_opt",
            "__cf_chl_tk",
            "cf-turnstile",
        ]
        if any(t in text for t in triggers):
            return True
        if "Loading..." in text and "window.location.replace" in text:
            return True
        return False
