import html as html_lib
import time
from urllib.parse import quote_plus

import aiohttp
from bs4 import BeautifulSoup

from constants.base_url import BITSEARCH
from helper.html_scraper import Scraper
from helper.magnet import find_hash

# bitsearch.to moved to bitsearch.eu (2026) with a new card-based layout.


class Bitsearch:
    _name = "Bit Search"

    def __init__(self):
        self.BASE_URL = BITSEARCH
        self.LIMIT = None

    def _parser(self, page_html):
        if not page_html:
            return None
        soup = BeautifulSoup(page_html, "html.parser")
        cards = soup.select("div.torrent-result-card")
        if not cards and "No results found" not in page_html:
            return None  # unexpected page: blocked or layout changed again

        data = []
        for card in cards:
            try:
                link = card.select_one("h3 a")
                magnet_a = card.select_one('a[href^="magnet:"]')
                if not link or not magnet_a:
                    continue
                magnet = html_lib.unescape(magnet_a["href"])
                info_hash = find_hash(magnet)
                if not info_hash:
                    continue
                meta = [s.get_text(strip=True) for s in card.select("div.torrent-result-meta")[0].select("span > span")]
                seeders = card.select_one('[data-swarm-field="seeders"]')
                leechers = card.select_one('[data-swarm-field="leechers"]')
                torrent_a = card.select_one('a[href^="/download/torrent/"]')
                data.append(
                    {
                        "name": link.get_text(strip=True),
                        "category": meta[0] if len(meta) > 0 else "",
                        "size": meta[1] if len(meta) > 1 else "",
                        "date": meta[2] if len(meta) > 2 else "",
                        "seeders": seeders.get_text(strip=True) if seeders else "0",
                        "leechers": leechers.get_text(strip=True) if leechers else "0",
                        "url": self.BASE_URL + link["href"],
                        "hash": info_hash,
                        "magnet": magnet,
                        "torrent": self.BASE_URL + torrent_a["href"] if torrent_a else None,
                    }
                )
            except (AttributeError, IndexError, KeyError):
                continue
            if self.LIMIT and len(data) >= self.LIMIT:
                break
        return {"data": data}

    async def _fetch(self, start_time, url):
        async with aiohttp.ClientSession() as session:
            pages = await Scraper().get_all_results(session, url)
        results = self._parser(pages[0] if pages else None)
        if results is not None:
            results["time"] = time.time() - start_time
            results["total"] = len(results["data"])
        return results

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        url = f"{self.BASE_URL}/search?q={quote_plus(query)}&sort=seeders&page={int(page or 1)}"
        results = await self._fetch(start_time, url)
        if results is not None:
            results["current_page"] = int(page or 1)
        return results

    async def trending(self, category, page, limit):
        self.LIMIT = limit
        return await self._fetch(time.time(), self.BASE_URL + "/trending")
