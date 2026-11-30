import time
from datetime import datetime, timezone
from urllib.parse import quote_plus

import aiohttp

from constants.base_url import APIBAY, PIRATEBAY
from constants.headers import HEADER_AIO
from helper.magnet import build_magnet

# apibay.org is The Pirate Bay's own JSON API; the HTML mirrors keep moving.
_NO_RESULTS_HASH = "0" * 40
_CATEGORY_GROUPS = {1: "Audio", 2: "Video", 3: "Applications", 4: "Games", 5: "Porn", 6: "Other"}
_TV_CATEGORIES = {205, 208}  # TV shows, HD TV shows


def human_size(num_bytes):
    size = float(num_bytes or 0)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if size < 1024 or unit == "TB":
            return f"{size:.2f} {unit}" if unit != "B" else f"{int(size)} B"
        size /= 1024


class PirateBay:
    _name = "Pirate Bay"

    def __init__(self):
        self.BASE_URL = PIRATEBAY
        self.LIMIT = None

    async def _get_json(self, path):
        try:
            # A query with no matches takes apibay ~20 s to answer.
            timeout = aiohttp.ClientTimeout(total=12)
            async with aiohttp.ClientSession() as session:
                async with session.get(APIBAY + path, headers=HEADER_AIO, timeout=timeout) as resp:
                    if resp.status != 200:
                        return None
                    return await resp.json(content_type=None)
        except Exception:
            return None

    def _transform(self, item):
        info_hash = str(item.get("info_hash") or "").upper()
        if not info_hash or info_hash == _NO_RESULTS_HASH:
            return None
        try:
            added = datetime.fromtimestamp(int(item.get("added") or 0), tz=timezone.utc).strftime("%Y-%m-%d")
        except (TypeError, ValueError):
            added = ""
        try:
            group = _CATEGORY_GROUPS.get(int(item.get("category") or 0) // 100, "Other")
        except (TypeError, ValueError):
            group = "Other"
        name = item.get("name") or ""
        return {
            "name": name,
            "size": human_size(item.get("size")),
            "seeders": str(item.get("seeders") or 0),
            "leechers": str(item.get("leechers") or 0),
            "category": group,
            "uploader": item.get("username") or "",
            "url": f"{self.BASE_URL}/description.php?id={item.get('id')}",
            "date": added,
            "hash": info_hash,
            "magnet": build_magnet(info_hash, name),
            "imdb": item.get("imdb") or None,
        }

    def _build(self, items, start_time, keep=None):
        if not isinstance(items, list):
            return None
        data = []
        for item in items:
            if keep is not None and not keep(item):
                continue
            row = self._transform(item)
            if row:
                data.append(row)
            if self.LIMIT and len(data) >= self.LIMIT:
                break
        return {
            "data": data,
            "current_page": 1,
            "total_pages": 1,
            "time": time.time() - start_time,
            "total": len(data),
        }

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        # Spaces must be "+": apibay returns nothing for "%20".
        items = await self._get_json(f"/q.php?q={quote_plus(query)}&cat=0")
        return self._build(items, start_time)

    async def trending(self, category, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        items = await self._get_json("/precompiled/data_top100_all.json")
        return self._build(items, start_time)

    async def recent(self, category, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        items = await self._get_json("/precompiled/data_top100_recent.json")
        keep = None
        if category == "tv":
            keep = lambda item: int(item.get("category") or 0) in _TV_CATEGORIES
        return self._build(items, start_time, keep)
