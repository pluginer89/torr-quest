import asyncio
import time
from bs4 import BeautifulSoup
from helper.asyncioPoliciesFix import decorator_asyncio_fix
from helper.cloudflare_scraper import CloudflareScraper
from constants.base_url import TORRENTFUNK


class TorrentFunk:
    _name = "Torrent Funk"
    def __init__(self):
        self.BASE_URL = TORRENTFUNK
        self.LIMIT = None
        self.cf = CloudflareScraper()

    @decorator_asyncio_fix
    async def _individual_scrap(self, url, obj):
        try:
            html = await self.cf.get_text(url, encoding="ISO-8859-1")
            if html is None:
                return None
            soup = BeautifulSoup(html, "html.parser")
            try:
                obj["torrent"] = soup.select_one(
                    "#right > main > div.content > table:nth-child(3) > tr > td:nth-child(2) > a"
                )["href"]
                obj["category"] = soup.select_one(
                    "#right > main > div.content > table:nth-child(7) > tr> td:nth-child(2) > a"
                ).text
                obj["hash"] = soup.select_one(
                    "#right > main > div.content > table:nth-child(7) > tr:nth-child(3) > td:nth-child(2)"
                ).text
            except:
                ...
        except:
            return None

    async def _get_torrent(self, result, urls):
        tasks = []
        for idx, url in enumerate(urls):
            for obj in result["data"]:
                if obj["url"] == url:
                    task = asyncio.create_task(
                        self._individual_scrap(url, result["data"][idx])
                    )
                    tasks.append(task)
        await asyncio.gather(*tasks)
        return result

    def _parser(self, htmls, idx=1):
        try:
            for html in htmls:
                soup = BeautifulSoup(html, "html.parser")
                list_of_urls = []
                my_dict = {"data": []}

                for tr in soup.select(".tmain tr")[idx:]:
                    td = tr.find_all("td")
                    if len(td) == 0:
                        continue
                    name = td[0].find("a").text
                    date = td[1].text
                    size = td[2].text
                    seeders = td[3].text
                    leechers = td[4].text
                    uploader = td[5].text
                    url = self.BASE_URL + td[0].find("a")["href"]
                    list_of_urls.append(url)
                    my_dict["data"].append(
                        {
                            "name": name,
                            "size": size,
                            "date": date,
                            "seeders": seeders,
                            "leechers": leechers,
                            "uploader": uploader if uploader else None,
                            "url": url,
                        }
                    )
                    if len(my_dict["data"]) == self.LIMIT:
                        break
                return my_dict, list_of_urls
        except:
            return None, None

    async def search(self, query, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        url = self.BASE_URL + "/all/torrents/{}/{}.html".format(query, page)
        return await self.parser_result(start_time, url, idx=6)

    async def parser_result(self, start_time, url, idx=1):
        html = await self.cf.get_text(url)
        if html is None:
            return None
        result, urls = self._parser([html], idx)
        if result:
            results = await self._get_torrent(result, urls)
            results["time"] = time.time() - start_time
            results["total"] = len(results["data"])
            return results
        return result

    async def trending(self, category, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        url = self.BASE_URL
        return await self.parser_result(start_time, url)

    async def recent(self, category, page, limit):
        self.LIMIT = limit
        start_time = time.time()
        if not category:
            url = self.BASE_URL + "/movies/recent.html"
        else:
            if category == "apps":
                category = "software"
            elif category == "tv":
                category = "television"
            elif category == "books":
                category = "ebooks"
            url = self.BASE_URL + "/{}/recent.html".format(category)
        return await self.parser_result(start_time, url)
