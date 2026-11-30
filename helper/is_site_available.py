from torrents.bitsearch import Bitsearch
from torrents.kickass import Kickass
from torrents.knaben import Knaben
from torrents.limetorrents import Limetorrent
from torrents.nyaa_si import NyaaSi
from torrents.pirate_bay import PirateBay
from torrents.yts import Yts
from torrents.torrentdownloadinfo import TorrentDownloadInfo
from torrents.torrentdownloads import TorrentDownloads

all_sites = {
    "nyaasi": {
        "website": NyaaSi,
        "trending_available": False,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": True,
        "recent_category_available": False,
        "categories": [],
        "limit": 50,
    },
    "piratebay": {
        "website": PirateBay,
        "trending_available": True,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": True,
        "recent_category_available": True,
        "categories": ["tv"],
        "limit": 100,
    },
    "yts": {
        "website": Yts,
        "trending_available": True,
        "trending_category": True,
        "search_by_category": True,
        "recent_available": True,
        "recent_category_available": True,
        "categories": [
            "action", "adventure", "animation", "biography", "comedy",
            "crime", "documentary", "drama", "family", "fantasy",
            "history", "horror", "music", "mystery", "romance",
            "sci-fi", "sport", "thriller", "war", "western",
        ],
        "limit": 50,
    },
    "limetorrent": {
        "website": Limetorrent,
        "trending_available": True,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": True,
        "recent_category_available": True,
        "categories": [
            "anime",
            "music",
            "games",
            "tv",
            "apps",
            "other",
            "movies",
            "books",
        ],  # applications and tv-shows
        "limit": 50,
    },
    "torrentdownloadinfo": {
        "website": TorrentDownloadInfo,
        "trending_available": False,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": False,
        "recent_category_available": False,
        "categories": [],
        "limit": 50,
    },
    "knaben": {
        "website": Knaben,
        "trending_available": False,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": False,
        "recent_category_available": False,
        "categories": [],
        "limit": 50,
    },
    "kickass": {
        "website": Kickass,
        "trending_available": True,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": True,
        "recent_category_available": False,
        "categories": [],
        "limit": 20,
    },
    "bitsearch": {
        "website": Bitsearch,
        "trending_available": True,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": False,
        "recent_category_available": False,
        "categories": [],
        "limit": 20,
    },
    "torrentdownloads": {
        "website": TorrentDownloads,
        "trending_available": False,
        "trending_category": False,
        "search_by_category": False,
        "recent_available": False,
        "recent_category_available": False,
        "categories": [],
        "limit": 25,
    },
}

sites_config = {
    key: {
        **site_info, 
        "website": site_info["website"]._name
    } for key, site_info in all_sites.items()
}

def check_if_site_available(site):
    if site in all_sites.keys():
        return all_sites
    return False
