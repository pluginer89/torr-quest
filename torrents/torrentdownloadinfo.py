import asyncio
import re
import time
import aiohttp
import math
from bs4 import BeautifulSoup
from helper.asyncioPoliciesFix import decorator_asyncio_fix
from helper.html_scraper import Scraper
from constants.base_url import TORRENTDOWNLOADINFO
from constants.headers import HEADER_AIO


class TorrentDownloadInfo:
    _name = "Torrent Download Info"
    def __init__(self):
        self.BASE_URL = TORRENTDOWNLOADINFO
        self.LIMIT = None

    @decorator_asyncio_fix
    async def _individual_scrap(self, session, url, obj, sem):
        async with sem:
            try:
                async with session.get(url, headers=HEADER_AIO) as res:
                    html = await res.text()
                    soup = BeautifulSoup(html, "html.parser")
                    try:
                        info_table = soup.find("table", class_="table3 torrentinfo")
                        hash_text = info_table.find_all("tr")[3].get_text(strip=True)
                        obj["hash"] = hash_text.split(":")[1].strip()
                    except:
                        ...
                    try:
                        magnet = soup.find(
                            "a", href=re.compile(r"^magnet:\?xt=urn:btih:")
                        )
                        obj["magnet"] = magnet["href"]
                    except:
                        ...
            except:
                return None

    async def _get_torrent(self, result, session, urls):
        tasks = []
        sem = asyncio.Semaphore(3)
        for idx, url in enumerate(urls):
            for obj in result["data"]:
                if obj["url"] == url:
                    task = asyncio.create_task(
                        self._individual_scrap(session, url, result["data"][idx], sem)
                    )
                    tasks.append(task)
        await asyncio.gather(*tasks)
        return result

    def _parser(self, htmls):
        try:
            for html in htmls:
                soup = BeautifulSoup(html, "html.parser")
                list_of_urls = []
                my_dict = {"data": []}

                tables = soup.find_all("table", class_="table2")
                if len(tables) < 2:
                    return None, None
                table = tables[1]
                for tr in table.find_all("tr")[1:]:
                    tds = tr.find_all("td")
                    if len(tds) < 5:
                        continue
                    name = tds[0].get_text(strip=True)
                    a_tag = tds[0].find("a", href=True)
                    if not a_tag:
                        continue
                    url = self.BASE_URL + a_tag["href"]
                    list_of_urls.append(url)
                    date = tds[1].get_text(strip=True)
                    size = tds[2].get_text(strip=True)
                    seeders = tds[3].get_text(strip=True)
                    leechers = tds[4].get_text(strip=True)
                    my_dict["data"].append(
                        {
                            "name": name,
                            "size": size,
                            "date": date,
                            "seeders": seeders,
                            "leechers": leechers,
                            "url": url,
                        }
                    )
                    if len(my_dict["data"]) == self.LIMIT:
                        break
                try:
                    h1 = soup.find("h1")
                    total_results = int(
                        h1.get_text(strip=True).split("of")[1].split("for")[0].replace(",", "").strip()
                    )
                    my_dict["total_pages"] = math.ceil(total_results / 50)
                except:
                    ...
                return my_dict, list_of_urls
        except:
            return None, None

    async def _execute(self, start_time, url, session):
        html = await Scraper().get_all_results(session, url)
        if not html or not html[0]:
            return None
        result, urls = self._parser(html)
        if result is not None:
            results = await self._get_torrent(result, session, urls)
            results["time"] = time.time() - start_time
            results["total"] = len(results["data"])
            return results
        return result

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        url = self.BASE_URL + "/search?q={}&p={}".format(query, page)
        async with aiohttp.ClientSession() as session:
            return await self._execute(start_time, url, session)

    async def trending(self, category, page, limit):
        return None

    async def recent(self, category, page, limit):
        return None
