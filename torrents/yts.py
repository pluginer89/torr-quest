import time
import aiohttp
from constants.base_url import YTS
from helper.magnet import build_magnet

API_BASE = "https://movies-api.accel.li/api/v2"


class Yts:
    _name = "YTS"

    def __init__(self):
        self.BASE_URL = YTS

    async def _fetch(self, params):
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{API_BASE}/list_movies.json",
                params=params,
                timeout=15,
            ) as resp:
                return await resp.json()

    @staticmethod
    def _transform(movie):
        torrents = []
        for t in movie.get("torrents", []):
            h = t["hash"]
            torrents.append(
                {
                    "quality": t["quality"],
                    "type": t["type"],
                    "size": t["size"],
                    "torrent": t["url"],
                    "magnet": build_magnet(h, movie["title"]),
                    "hash": h,
                    "seeders": t.get("seeds", 0),
                    "leechers": t.get("peers", 0),
                }
            )
        return {
            "name": movie.get("title_long", movie["title"]),
            "date": movie.get("date_uploaded", ""),
            "genre": movie.get("genres", []),
            "rating": str(movie.get("rating", "")),
            "poster": movie.get("medium_cover_image", ""),
            "description": movie.get(
                "description_full", movie.get("summary", "")
            ),
            "runtime": str(movie.get("runtime", "")),
            "screenshot": [],
            "url": movie.get("url", ""),
            "torrents": torrents,
        }

    def _build(self, data, start_time):
        if data.get("status") != "ok":
            return None
        d = data["data"]
        movies = d.get("movies", [])
        total = d.get("movie_count", 0)
        limit = d.get("limit", 20)
        page = d.get("page_number", 1)
        return {
            "data": [self._transform(m) for m in movies],
            "current_page": page,
            "total_pages": max(1, (total + limit - 1) // limit) if total > 0 else 1,
            "time": time.time() - start_time,
            "total": len(movies),
        }

    async def search(self, query, page, limit):
        start = time.time()
        data = await self._fetch(
            {"query_term": query, "page": page, "limit": limit}
        )
        return self._build(data, start)

    async def trending(self, category, page, limit):
        start = time.time()
        params = {
            "sort_by": "download_count",
            "order_by": "desc",
            "page": page,
            "limit": limit,
        }
        if category:
            params["genre"] = category
        data = await self._fetch(params)
        return self._build(data, start)

    async def recent(self, category, page, limit):
        start = time.time()
        params = {
            "sort_by": "date_added",
            "order_by": "desc",
            "page": page,
            "limit": limit,
        }
        if category:
            params["genre"] = category
        data = await self._fetch(params)
        return self._build(data, start)

    async def search_by_category(self, query, category, page, limit):
        start = time.time()
        data = await self._fetch(
            {
                "query_term": query,
                "genre": category,
                "page": page,
                "limit": limit,
            }
        )
        return self._build(data, start)
