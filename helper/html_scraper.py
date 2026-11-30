import os
import asyncio
import logging
import aiohttp
from .asyncioPoliciesFix import decorator_asyncio_fix
from constants.headers import HEADER_AIO

HTTP_PROXY = os.environ.get("HTTP_PROXY", None)


class Scraper:
    @decorator_asyncio_fix
    async def _get_html(self, session, url):
        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with session.get(url, headers=HEADER_AIO, proxy=HTTP_PROXY, timeout=timeout) as r:
                return await r.text()
        except asyncio.TimeoutError:
            logging.warning(f"Timeout fetching {url}")
            return None
        except Exception as e:
            logging.warning(f"Error fetching {url}: {e}")
            return None

    async def get_all_results(self, session, url):
        return await asyncio.gather(asyncio.create_task(self._get_html(session, url)))
