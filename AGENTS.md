# AGENTS.md

## Repo overview

FastAPI torrent search server (Warp MediaCenter's link source). 9 registered sources — JSON APIs where they exist (apibay for The Pirate Bay, Knaben, YTS), `aiohttp` + `BeautifulSoup` scrapers elsewhere, with a Cloudflare fallback stack **`cloudscraper` → `playwright`**. No database, no ORM.

## Entrypoint

`main.py:72` — `uvicorn.run(app, host="0.0.0.0", port=8009)`.
Also exposes `handler = Mangum(app)` for AWS Lambda/API Gateway.

## Commands

```sh
pip install -r requirements.txt
playwright install chromium          # required for Cloudflare bypass
python main.py                    # dev server on :8009
uvicorn main:app --host 0.0.0.0 --port 8009  # production-style
gunicorn -w 4 -k uvicorn.workers.UvicornWorker main:app  # via Procfile (Heroku)
```

No tests, no linter, no type checker — none configured in the repo.

## Architecture

| Directory | Purpose |
|-----------|---------|
| `routers/v1/` | FastAPI route definitions (search, trending, recent, category, combo, sites, search_url) |
| `torrents/` | One class per site. Each implements `search()`, `trending()`, `recent()` (and `search_by_category()` where supported); return `None` when the site is down/blocked/changed, `{"data": []}` when nothing matched. Files not in the registry (1337x, TorLock, TorrentFunk, YourBitTorrent, TorrentGalaxy, MagnetDL, Zooqle, LibGen) are Cloudflare-challenged or dead |
| `helper/is_site_available.py` | Single source of truth: site registry with capabilities & limits |
| `helper/cloudflare_scraper.py` | Dual‑backend: tries `cloudscraper` (sync‑in‑thread), falls back to `playwright` if it detects a challenge page |
| `helper/html_scraper.py` | `aiohttp`‑based fetcher for non‑Cloudflare scrapers, with 15s timeout |
| `helper/dependencies.py` | Auth dependency using `PYTORRENT_API_KEY` env var |
| `constants/base_url.py` | Site base URLs |
| `constants/headers.py` | Shared HTTP headers |

## Router pattern

All v1 routes use double decoration for trailing-slash tolerance:
```python
@router.get("/")
@router.get("")
async def handler(...):
```

## Auth

- Set `PYTORRENT_API_KEY` env var to enable authentication (optional; unset = no auth).
- Clients pass the key in the `X-API-Key` header.
- README says `PYTORRENTS_API_KEY` / `x-api-key` — code is the source of truth.

## Proxy

Set `HTTP_PROXY` env var to route scrapers through a proxy (e.g., `dperson/torproxy`).

## Quirks & conventions

- **Minimum Python 3.8** (Dockerfile uses `python:3.8`).
- **FastAPI 0.104.1 pinned** in requirements.txt.
- **Playwright browsers must be installed separately** after `pip install`: `playwright install chromium`.
- `asyncioPoliciesFix.py` workaround only matters on Windows (Python 3.8+).
- `routers/v1/catergory_router.py` has a typo in filename — keep the misspelled name for consistency.
- Each scraper class is instantiated fresh per request: `all_sites[site]["website"]().search(...)`.
- **Cloudflare bypass** uses two‑layer fallback: `cloudscraper` (sync‑in‑thread) first; if the response is a challenge page (`"Just a moment"`, `cf_chl_opt`, `Loading...`+redirect, or <500 bytes), Playwright headless browser is started as fallback. Playwright browser is a lazy singleton (shared across requests).
- Don't treat `challenge-platform` as a challenge marker: Cloudflare injects that beacon into every proxied page.
- 1337x/TorLock/TorrentFunk/YourBitTorrent show a Cloudflare managed (human-check) challenge that neither cloudscraper nor headless Playwright passes; 1337x content arrives through Knaben instead.
- Registered sources: nyaasi, piratebay (apibay.org JSON; spaces must be `+`), yts, limetorrent, torrentdownloadinfo (magnet built from the hash in the result URL), knaben (POST JSON API), kickass, bitsearch (bitsearch.eu, `sort=seeders`), torrentdownloads (torrentdownloads.pro; detail page per row for the hash).
- `/api/v1/all/*` tags every row with `source` (registry key), caps each site at `SITE_TIMEOUT` (20 s) and lists sites that failed or timed out in `failed_sites`.
- Build magnets with `helper/magnet.py` (`build_magnet`, `find_hash`).
- **YTS** uses the unofficial JSON API at `https://movies-api.accel.li/api/v2` (YIFY v2 API format) instead of HTML scraping. Much faster than scraper-based providers.
- `helper/is_site_available.py` is the site registry — add new sites there and create a class in `torrents/`.
- No test suite, no CI, no pre-commit hooks.
- Deploy targets: Render (`render.yaml`), Heroku (`Procfile`, `app.json`), Okteto (`okteto-stack.yaml`), Docker (`Dockerfile`, `docker-compose.yml`).
