import time
import aiohttp
import math
from bs4 import BeautifulSoup
from helper.html_scraper import Scraper
from helper.magnet import build_magnet, find_hash
from constants.base_url import TORRENTDOWNLOADINFO


class TorrentDownloadInfo:
    _name = "Torrent Download Info"
    def __init__(self):
        self.BASE_URL = TORRENTDOWNLOADINFO
        self.LIMIT = None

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
                    a_tag = tds[0].find("a", href=True)
                    if not a_tag:
                        continue
                    # The link text alone; the cell also holds "» Movies".
                    name = " ".join(a_tag.get_text().split())
                    category_tag = tds[0].find("span", class_="smallish")
                    category = category_tag.get_text(strip=True).lstrip("»").strip() if category_tag else None
                    url = self.BASE_URL + a_tag["href"]
                    list_of_urls.append(url)
                    # The info hash is the first path segment of the result
                    # URL, so no detail page is needed for the magnet.
                    info_hash = find_hash(a_tag["href"])
                    if not info_hash:
                        continue
                    date = tds[1].get_text(strip=True)
                    size = tds[2].get_text(strip=True)
                    seeders = tds[3].get_text(strip=True).replace(",", "")
                    leechers = tds[4].get_text(strip=True).replace(",", "")
                    my_dict["data"].append(
                        {
                            "name": name,
                            "size": size,
                            "date": date,
                            "seeders": seeders,
                            "leechers": leechers,
                            "category": category,
                            "url": url,
                            "hash": info_hash,
                            "magnet": build_magnet(info_hash, name),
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
        result, _ = self._parser(html)
        if result is not None:
            result["time"] = time.time() - start_time
            result["total"] = len(result["data"])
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
