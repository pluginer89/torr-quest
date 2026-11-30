import re
from urllib.parse import quote

TRACKERS = (
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://tracker.openbittorrent.com:6969/announce",
)

_HASH = re.compile(r"\b([a-fA-F0-9]{40})\b")


def find_hash(text):
    """First 40-char hex info hash in ``text`` (URL, magnet, ...), upper-cased."""
    match = _HASH.search(text or "")
    return match.group(1).upper() if match else None


def build_magnet(info_hash, name=""):
    """Magnet URI with a URL-encoded display name and public trackers."""
    trackers = "".join("&tr=" + quote(t, safe="") for t in TRACKERS)
    return f"magnet:?xt=urn:btih:{info_hash}&dn={quote(name or '', safe='')}{trackers}"
