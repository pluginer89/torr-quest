from fastapi import APIRouter, status
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple
from helper.is_site_available import check_if_site_available
import time
import asyncio
from helper.error_messages import error_handler
from helper.source import tag_source

# Per-site cap so one slow site can't push the combined call past a
# client's timeout (Warp waits 30 s).
SITE_TIMEOUT = 20


router = APIRouter(tags=["Combo Routes"])


def _resolve_limit(requested_limit: int, site_limit: int) -> int:
    if requested_limit <= 0 or requested_limit > site_limit:
        return site_limit
    return requested_limit


async def _collect_combo_results(
    sites_list: List[str],
    build_call: Callable[[str], Awaitable[Optional[Dict[str, Any]]]],
) -> Tuple[Dict[str, Any], int]:
    tasks: List[asyncio.Task] = []
    task_sites: List[str] = []

    for site in sites_list:
        task_sites.append(site)
        tasks.append(asyncio.create_task(asyncio.wait_for(build_call(site), SITE_TIMEOUT)))

    combo: Dict[str, Any] = {"data": []}
    total_torrents_overall = 0
    failed_sites: List[Dict[str, str]] = []

    results = await asyncio.gather(*tasks, return_exceptions=True)
    for site, res in zip(task_sites, results):
        if isinstance(res, asyncio.TimeoutError):
            failed_sites.append({"site": site, "error": f"timed out after {SITE_TIMEOUT}s"})
            continue
        if isinstance(res, Exception):
            failed_sites.append({"site": site, "error": str(res) or type(res).__name__})
            continue
        if not isinstance(res, dict):
            # Scrapers return None when the site is down, blocked or changed.
            failed_sites.append({"site": site, "error": "unavailable"})
            continue
        tag_source(res, site)

        torrents = res.get("data")
        if isinstance(torrents, list) and torrents:
            combo["data"].extend(torrents)

        site_total = res.get("total", 0)
        if isinstance(site_total, int):
            total_torrents_overall += site_total
        elif isinstance(torrents, list):
            total_torrents_overall += len(torrents)

    if failed_sites:
        combo["failed_sites"] = failed_sites

    return combo, total_torrents_overall


@router.get("/search")
async def get_search_combo(query: str, limit: Optional[int] = 0):
    start_time = time.time()
    query = query.lower()
    all_sites = check_if_site_available("limetorrent")
    sites_list = list(all_sites.keys())

    requested_limit = int(limit or 0)

    async def _run(site: str) -> Optional[Dict[str, Any]]:
        site_limit = _resolve_limit(requested_limit, all_sites[site]["limit"])
        return await all_sites[site]["website"]().search(query, page=1, limit=site_limit)

    COMBO, total_torrents_overall = await _collect_combo_results(sites_list, _run)
    COMBO["time"] = time.time() - start_time
    COMBO["total"] = total_torrents_overall

    if len(COMBO["data"]) == 0:
        return error_handler(
            status_code=status.HTTP_404_NOT_FOUND,
            json_message={"error": "Result not found."},
        )
    return COMBO


@router.get("/trending")
async def get_all_trending(limit: Optional[int] = 0):
    start_time = time.time()
    # * just getting all_sites dictionary
    all_sites = check_if_site_available("limetorrent")
    sites_list = [
        site
        for site in all_sites.keys()
        if all_sites[site]["trending_available"] and all_sites[site]["website"]
    ]
    requested_limit = int(limit or 0)

    async def _run(site: str) -> Optional[Dict[str, Any]]:
        site_limit = _resolve_limit(requested_limit, all_sites[site]["limit"])
        return await all_sites[site]["website"]().trending(
            category=None,
            page=1,
            limit=site_limit,
        )

    COMBO, total_torrents_overall = await _collect_combo_results(sites_list, _run)
    COMBO["time"] = time.time() - start_time
    COMBO["total"] = total_torrents_overall

    if len(COMBO["data"]) == 0:
        return error_handler(
            status_code=status.HTTP_404_NOT_FOUND,
            json_message={"error": "Result not found."},
        )
    return COMBO


@router.get("/recent")
async def get_all_recent(limit: Optional[int] = 0):
    start_time = time.time()
    # just getting all_sites dictionary
    all_sites = check_if_site_available("limetorrent")
    sites_list = [
        site
        for site in all_sites.keys()
        if all_sites[site]["recent_available"] and all_sites[site]["website"]
    ]
    requested_limit = int(limit or 0)

    async def _run(site: str) -> Optional[Dict[str, Any]]:
        site_limit = _resolve_limit(requested_limit, all_sites[site]["limit"])
        return await all_sites[site]["website"]().recent(
            category=None,
            page=1,
            limit=site_limit,
        )

    COMBO, total_torrents_overall = await _collect_combo_results(sites_list, _run)
    COMBO["time"] = time.time() - start_time
    COMBO["total"] = total_torrents_overall

    if len(COMBO["data"]) == 0:
        return error_handler(
            status_code=status.HTTP_404_NOT_FOUND,
            json_message={"error": "Result not found."},
        )
    return COMBO
