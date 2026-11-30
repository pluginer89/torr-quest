import asyncio
import math
import re
import time
from urllib.parse import quote_plus

import aiohttp
from bs4 import BeautifulSoup

from constants.base_url import TORRENTDOWNLOADS
from constants.headers import HEADER_AIO
from helper.magnet import build_magnet, find_hash

# Ported from the old Torr - Quest ``Scraper_torrdownloads``. Result rows only
# carry a numeric id, so each row's detail page is fetched for the info hash.

_DETAIL_CONCURRENCY = 8
_DETAIL_TIMEOUT = 10


class TorrentDownloads:
    _name = "Torrent Downloads"

    def __init__(self):
        self.BASE_URL = TORRENTDOWNLOADS
        self.LIMIT = None

    async def _get(self, session, url, timeout):
        try:
            async with session.get(
                url, headers=HEADER_AIO, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as resp:
                if resp.status != 200:
                    return None
                return await resp.text(errors="ignore")
        except Exception:
            return None

    def _parse_list(self, page_html):
        soup = BeautifulSoup(page_html, "html.parser")
        rows = []
        for div in soup.find_all("div", class_="grey_bar3"):
            link = div.find("a", href=re.compile(r"^/torrent/\d+/"))
            spans = div.find_all("span", recursive=False)
            if not link or len(spans) < 4:
                continue  # header rows and the sponsored rows at the top
            # span order: health (image), leechers, seeders, size
            rows.append(
                {
                    "name": link.get_text(strip=True),
                    "leechers": spans[1].get_text(strip=True),
                    "seeders": spans[2].get_text(strip=True),
                    "size": spans[3].get_text(strip=True).replace("\xa0", " "),
                    "url": self.BASE_URL + link["href"],
                }
            )
            if self.LIMIT and len(rows) >= self.LIMIT:
                break
        total_pages = None
        num = soup.find("span", class_="num")
        if num and num.get_text(strip=True).isdigit():
            total_pages = max(1, math.ceil(int(num.get_text(strip=True)) / 50))
        return rows, total_pages

    async def _fill_hash(self, session, sem, row):
        async with sem:
            page_html = await self._get(session, row["url"], _DETAIL_TIMEOUT)
        if not page_html:
            return
        match = re.search(r'href="(magnet:\?xt=urn:btih:[^"]+)"', page_html)
        magnet = match.group(1).replace("&amp;", "&") if match else None
        info_hash = find_hash(magnet or "") or find_hash(
            (re.search(r"Infohash:</span>\s*([A-Fa-f0-9]{40})", page_html) or [None, ""])[1]
        )
        if info_hash:
            row["hash"] = info_hash
            row["magnet"] = magnet or build_magnet(info_hash, row["name"])

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        url = f"{self.BASE_URL}/search/?page={int(page or 1)}&search={quote_plus(query)}"
        async with aiohttp.ClientSession() as session:
            page_html = await self._get(session, url, 15)
            if page_html is None:
                return None
            rows, total_pages = self._parse_list(page_html)
            sem = asyncio.Semaphore(_DETAIL_CONCURRENCY)
            await asyncio.gather(*(self._fill_hash(session, sem, row) for row in rows))
        data = [row for row in rows if row.get("magnet")]
        return {
            "data": data,
            "current_page": int(page or 1),
            "total_pages": total_pages,
            "time": time.time() - start_time,
            "total": len(data),
        }

    async def trending(self, category, page, limit):
        return None

    async def recent(self, category, page, limit):
        return None
