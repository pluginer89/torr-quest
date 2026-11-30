import time

import aiohttp

from constants.base_url import KNABEN_API
from constants.headers import HEADER_AIO
from helper.magnet import build_magnet
from torrents.pirate_bay import human_size

# Knaben indexes The Pirate Bay, 1337x, YTS, Nyaa and others, and serves the
# results as JSON — this is how 1337x content arrives without its Cloudflare
# challenge.


class Knaben:
    _name = "Knaben"

    def __init__(self):
        self.BASE_URL = "https://knaben.org"
        self.LIMIT = None

    async def _post(self, body):
        try:
            timeout = aiohttp.ClientTimeout(total=15)
            headers = {"User-Agent": HEADER_AIO["User-Agent"], "Content-Type": "application/json"}
            async with aiohttp.ClientSession() as session:
                async with session.post(KNABEN_API, json=body, headers=headers, timeout=timeout) as resp:
                    if resp.status != 200:
                        return None
                    return await resp.json(content_type=None)
        except Exception:
            return None

    @staticmethod
    def _transform(hit):
        info_hash = str(hit.get("hash") or "").upper()
        magnet = hit.get("magnetUrl") or ""
        if not magnet and not info_hash:
            return None
        name = hit.get("title") or ""
        return {
            "name": name,
            "size": human_size(hit.get("bytes")),
            "seeders": str(hit.get("seeders") or 0),
            "leechers": str(hit.get("peers") or 0),
            "category": hit.get("category") or "",
            "date": str(hit.get("date") or "")[:10],
            "url": hit.get("details") or "",
            "hash": info_hash,
            "magnet": magnet or build_magnet(info_hash, name),
            "tracker": hit.get("tracker") or "",
        }

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        size = limit or 50
        data = await self._post(
            {
                "search_type": "100%",
                "search_field": "title",
                "query": query,
                "order_by": "seeders",
                "order_direction": "desc",
                "from": max(0, (int(page or 1) - 1) * size),
                "size": size,
                "hide_unsafe": True,
                "hide_xxx": True,
            }
        )
        if not isinstance(data, dict):
            return None
        rows = [row for row in (self._transform(hit) for hit in data.get("hits") or []) if row]
        total = (data.get("total") or {}).get("value") or len(rows)
        return {
            "data": rows,
            "current_page": int(page or 1),
            "total_pages": max(1, -(-int(total) // size)),
            "time": time.time() - start_time,
            "total": len(rows),
        }

    async def trending(self, category, page, limit):
        return None

    async def recent(self, category, page, limit):
        return None
