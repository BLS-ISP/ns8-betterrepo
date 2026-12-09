#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json
import re
import sys
import urllib.parse

import agent
import requests
import semver

from . import state

CATALOG_CACHE_TTL = 3600
CATALOG_ERROR_TTL = 60
MAX_CATALOG_BYTES = 5 * 1024 * 1024
MAX_REDIRECTS = 5
HTTP_TIMEOUT = 8


def get_http_session():
    osession = requests.Session()
    osession.headers = {
        "User-Agent": "ns8-downloader",
    }
    return osession


def _origin_tuple(url):
    parsed = urllib.parse.urlparse(url)
    default_port = 443 if parsed.scheme == "https" else 80
    return (parsed.scheme.lower(), (parsed.hostname or "").lower(), parsed.port or default_port)


def http_get_bounded(osession, url, max_bytes=MAX_CATALOG_BYTES, timeout=HTTP_TIMEOUT, require_https=True):
    """Fetch url with bounded redirects, preventing HTTPS downgrade and cross-origin auth leaks."""
    initial_origin = _origin_tuple(url)
    current_url = url
    for _ in range(MAX_REDIRECTS + 1):
        if _origin_tuple(current_url) != initial_origin:
            osession.auth = None
            if hasattr(osession, "headers") and isinstance(osession.headers, dict):
                for hdr in [k for k in list(osession.headers.keys()) if k.lower() == "authorization"]:
                    osession.headers.pop(hdr, None)
        with osession.get(
            current_url,
            timeout=timeout,
            stream=True,
            allow_redirects=False,
        ) as resp:
            if resp.status_code in (301, 302, 303, 307, 308) and resp.headers.get("Location"):
                next_url = urllib.parse.urljoin(current_url, resp.headers["Location"])
                if require_https and not state.is_valid_catalog_url(next_url):
                    raise ValueError("invalid_redirect_url")
                if not require_https and not state.is_valid_repo_url(next_url):
                    raise ValueError("invalid_redirect_url")
                current_url = next_url
                continue
            resp.raise_for_status()
            chunks = []
            total = 0
            for chunk in resp.iter_content(chunk_size=65536):
                if not chunk:
                    continue
                total += len(chunk)
                if total > max_bytes:
                    raise ValueError("payload_too_large")
                chunks.append(chunk)
            raw_text = b"".join(chunks).decode("utf-8")
            updated = resp.headers.get("Last-Modified", "")
            return raw_text, updated
    raise ValueError("too_many_redirects")


def suggest_repo_name(forge_id, existing_names=()):
    """Suggest a clean, unique repository slug for a community forge.

    Reserved built-in repository names ('default', 'subscription', 'nethforge')
    are never assigned to untrusted catalog entries.
    """
    slug = re.sub(r"[^a-z0-9_-]+", "-", str(forge_id or "").lower()).strip("-")
    if not slug:
        slug = "community"
    if slug in state.RESERVED_REPO_NAMES:
        slug = f"community-{slug}"
    base = slug
    existing = {str(n).lower() for n in existing_names}
    if base not in existing:
        return base
    suffix = 2
    while f"{base}-{suffix}" in existing:
        suffix += 1
    return f"{base}-{suffix}"


def _validate_catalog_payload(payload):
    return (
        isinstance(payload, dict)
        and isinstance(payload.get("forges"), list)
        and isinstance(payload.get("apps"), list)
    )


def fetch_catalog(rdb, url, force_refresh=False, module_id=None):
    """Fetch and cache the remote ns8-apps catalog JSON in module/<id>/catalog_cache."""
    cache_key = state.key_catalog_cache(module_id)
    if not force_refresh:
        hcache = rdb.hgetall(cache_key) or {}
        if hcache.get("url") == url:
            if hcache.get("error"):
                return None, hcache.get("error_message") or "catalog_unreachable"
            cached_data = hcache.get("data")
            if cached_data:
                try:
                    parsed = json.loads(cached_data)
                    if _validate_catalog_payload(parsed):
                        return parsed, ""
                except Exception as ex:
                    print(agent.SD_WARNING + "Invalid cached catalog JSON:", ex, file=sys.stderr)

    try:
        with get_http_session() as osession:
            raw_text, updated = http_get_bounded(
                osession,
                url,
                max_bytes=MAX_CATALOG_BYTES,
                timeout=HTTP_TIMEOUT,
                require_https=True,
            )
        parsed = json.loads(raw_text)
        if not _validate_catalog_payload(parsed):
            raise ValueError("invalid_catalog_format")
    except Exception as ex:
        err_msg = str(ex) or "catalog_unreachable"
        print(agent.SD_WARNING + f"Fetching app catalog {url}:", ex, file=sys.stderr)
        rdb.delete(cache_key)
        rdb.hset(
            cache_key,
            mapping={
                "error": "1",
                "url": url,
                "error_message": err_msg,
            },
        )
        rdb.expire(cache_key, CATALOG_ERROR_TTL)
        return None, err_msg

    rdb.delete(cache_key)
    rdb.hset(
        cache_key,
        mapping={
            "data": raw_text,
            "url": url,
            "updated": updated,
        },
    )
    rdb.expire(cache_key, CATALOG_CACHE_TTL)
    return parsed, ""


def calc_certification_level(authority, source, has_subscription=False):
    if authority in ("distfeed.nethserver.org", "subscription.nethserver.com"):
        cert_level = 3
    elif authority == "forge.nethserver.org":
        cert_level = 2
    else:
        cert_level = 1
    if cert_level == 3 and (
        source.startswith("ghcr.io/nethserver/") or source.startswith("ghcr.io/nethesis/")
    ):
        cert_level = 5 if has_subscription else 4
    return cert_level


def _variant_min_core_ok(min_core_str, leader_core_version):
    if not min_core_str:
        return True
    try:
        min_core = semver.Version.parse(str(min_core_str))
    except Exception:
        return True
    return leader_core_version >= min_core


def build_catalog_view(
    rdb,
    config,
    configured_repos,
    installed_by_source,
    leader_core_version,
    has_subscription,
    force_refresh=False,
    module_id=None,
):
    """Build the enriched Community App Catalog view.

    When config['catalog_enabled'] is False, returns immediately with zero
    outbound network traffic. Never hard-blocks rootfull apps; flags them
    with 'rootfull' and 'subscription_rootfull_warning' for transparent UI notice.
    """
    result = {
        "enabled": bool(config["catalog_enabled"]),
        "url": config["catalog_url"],
        "default_url": config["default_catalog_url"],
        "subscription_is_active": bool(has_subscription),
        "leader_core_version": str(leader_core_version),
        "generated_at": None,
        "fetch_error": "",
        "forges": [],
        "apps": [],
    }

    if not config["catalog_enabled"]:
        return result

    raw_catalog, fetch_error = fetch_catalog(
        rdb,
        config["catalog_url"],
        force_refresh=force_refresh,
        module_id=module_id,
    )
    if raw_catalog is None:
        result["fetch_error"] = fetch_error or "catalog_unreachable"
        return result

    existing_names = [r["name"] for r in configured_repos]
    url_to_repo = {}
    for repo in configured_repos:
        norm = state.normalize_repo_url(repo.get("url"))
        if norm and norm not in url_to_repo:
            url_to_repo[norm] = repo

    assigned_names = list(existing_names)
    enriched_forges = []
    forge_by_id = {}
    for forge in raw_catalog.get("forges", []):
        if not isinstance(forge, dict) or not isinstance(forge.get("id"), str) or not forge["id"]:
            continue
        raw_url = forge.get("url")
        if not state.is_valid_catalog_url(raw_url):
            continue
        fcopy = dict(forge)
        fcopy["url"] = state.normalize_repo_url(raw_url)
        raw_alt = fcopy.get("alt_url")
        fcopy["alt_url"] = state.normalize_repo_url(raw_alt) if state.is_valid_catalog_url(raw_alt) else None
        fcopy["name"] = str(fcopy.get("name") or fcopy["id"])
        fcopy["kind"] = str(fcopy.get("kind") or "community")
        if not isinstance(fcopy.get("app_count"), int):
            fcopy["app_count"] = 0

        matched = None
        for candidate in (fcopy["url"], fcopy["alt_url"]):
            if candidate and candidate in url_to_repo:
                matched = url_to_repo[candidate]
                break

        if matched:
            fcopy["configured"] = True
            fcopy["enabled"] = bool(matched["status"])
            fcopy["testing"] = bool(matched["testing"])
            fcopy["local_name"] = matched["name"]
            fcopy["suggested_repo_name"] = matched["name"]
            fcopy["priority"] = matched["priority"]
            fcopy["suggested_priority"] = matched["priority"]
        else:
            suggested = suggest_repo_name(fcopy["id"], assigned_names)
            assigned_names.append(suggested)
            suggested_prio = state.default_repository_priority("", fcopy["url"])
            fcopy["configured"] = False
            fcopy["enabled"] = False
            fcopy["testing"] = False
            fcopy["local_name"] = None
            fcopy["suggested_repo_name"] = suggested
            fcopy["priority"] = suggested_prio
            fcopy["suggested_priority"] = suggested_prio

        enriched_forges.append(fcopy)
        forge_by_id[fcopy["id"]] = fcopy

    enriched_apps = []
    for app in raw_catalog.get("apps", []):
        if not isinstance(app, dict) or not isinstance(app.get("id"), str) or not app["id"]:
            continue
        acopy = dict(app)
        acopy["categories"] = [str(c) for c in (app.get("categories") or []) if isinstance(c, str)]
        acopy["official"] = bool(app.get("official", False))
        enriched_variants = []
        for variant in app.get("variants") or []:
            if not isinstance(variant, dict):
                continue
            raw_forges = [
                str(f) for f in (variant.get("forges") or []) if isinstance(f, str) and f in forge_by_id
            ]
            if not raw_forges:
                continue
            vcopy = dict(variant)
            vcopy["forges"] = raw_forges
            vcopy["developer"] = str(vcopy.get("developer") or raw_forges[0])
            vcopy["kind"] = str(vcopy.get("kind") or forge_by_id[raw_forges[0]]["kind"])
            if not isinstance(vcopy.get("description"), dict):
                vcopy["description"] = {}
            if not isinstance(vcopy.get("docs"), dict):
                vcopy["docs"] = {}
            if not isinstance(vcopy.get("checks"), dict):
                vcopy["checks"] = {}
            vcopy["archived"] = bool(vcopy.get("archived", False))

            primary_forge = forge_by_id[raw_forges[0]]
            try:
                authority = urllib.parse.urlparse(primary_forge["url"]).hostname or ""
            except Exception:
                authority = ""
            source = str(vcopy.get("source") or "")
            cert_level = calc_certification_level(authority, source, has_subscription=has_subscription)
            tech = vcopy.get("tech") if isinstance(vcopy.get("tech"), dict) else {}
            is_rootfull = bool(tech.get("rootfull", False))
            min_core_ok = _variant_min_core_ok(vcopy.get("min_core"), leader_core_version)
            sub_rootfull_warning = bool(has_subscription and is_rootfull and cert_level < 3)
            testing_only = bool(not vcopy.get("stable") and vcopy.get("testing"))

            vcopy["certification_level"] = cert_level
            vcopy["rootfull"] = is_rootfull
            vcopy["min_core_ok"] = min_core_ok
            vcopy["subscription_rootfull_warning"] = sub_rootfull_warning
            vcopy["testing_only"] = testing_only
            vcopy["installed"] = installed_by_source.get(source, [])
            enriched_variants.append(vcopy)

        if not enriched_variants:
            continue
        acopy["name"] = str(app.get("name") or enriched_variants[0].get("name") or app["id"])
        acopy["variants"] = enriched_variants
        enriched_apps.append(acopy)

    generated_at = raw_catalog.get("generated_at")
    result["generated_at"] = generated_at if isinstance(generated_at, str) else None
    result["forges"] = enriched_forges
    result["apps"] = enriched_apps
    return result
