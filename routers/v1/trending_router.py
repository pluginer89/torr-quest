from fastapi import APIRouter
from fastapi import status
from typing import Optional
from helper.is_site_available import check_if_site_available
from helper.error_messages import error_handler
from helper.source import tag_source

router = APIRouter(tags=["Trending Torrents"])


@router.get("/")
@router.get("")
async def get_trending(
    site: str,
    limit: Optional[int] = 0,
    category: Optional[str] = None,
    page: Optional[int] = 1,
):
    site = site.lower()
    all_sites = check_if_site_available(site)
    category = category.lower() if category is not None else None
    if all_sites:
        limit = (
            all_sites[site]["limit"]
            if limit == 0 or limit > all_sites[site]["limit"]
            else limit
        )
        if all_sites[site]["trending_available"]:
            if not category is None and not all_sites[site]["trending_category"]:
                return error_handler(
                    status_code=status.HTTP_404_NOT_FOUND,
                    json_message={
                        "error": "Search by trending category not available for {}.".format(
                            site
                        )
                    },
                )
            if not category is None and category not in all_sites[site]["categories"]:
                return error_handler(
                    status_code=status.HTTP_404_NOT_FOUND,
                    json_message={
                        "error": "Selected category not available.",
                        "available_categories": all_sites[site]["categories"],
                    },
                )
            resp = await all_sites[site]["website"]().trending(category, page, limit)
            if resp is None:
                return error_handler(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    json_message={
                        "error": "Failed to fetch results from this site. It may be blocked, down, or unreachable."
                    },
                )
            elif len(resp["data"]) > 0:
                return tag_source(resp, site)
            else:
                return error_handler(
                    status_code=status.HTTP_404_NOT_FOUND,
                    json_message={"error": "Result not found."},
                )
        else:
            return error_handler(
                status_code=status.HTTP_404_NOT_FOUND,
                json_message={
                    "error": "Trending search not availabe for {}.".format(site)
                },
            )
    return error_handler(
        status_code=status.HTTP_404_NOT_FOUND,
        json_message={"error": "Selected Site Not Available"},
    )
