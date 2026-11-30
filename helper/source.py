def tag_source(resp, site):
    """Stamp every result with the registry key of the site it came from."""
    if isinstance(resp, dict):
        for item in resp.get("data") or []:
            if isinstance(item, dict):
                item.setdefault("source", site)
    return resp
