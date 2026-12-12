#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

from datetime import datetime, timezone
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
STALE_RELEASE_DAYS = 365
ACTIVE_RELEASE_DAYS = 90
QUALITY_CHECK_ORDER = (
    "repository",
    "docs",
    "license",
    "min_core",
    "categories",
    "logo",
    "description",
    "translations",
    "screenshots",
    "topic",
)


def get_http_session():
    osession = requests.Session()
    osession.headers = {
        "User-Agent": "ns8-downloader",
        "Accept-Encoding": "gzip, deflate",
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


def _parse_iso_datetime(value):
    if not value or not isinstance(value, str):
        return None
    raw = value.strip()
    if not raw:
        return None
    try:
        if raw.endswith("Z"):
            raw = raw[:-1] + "+00:00"
        dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def evaluate_variant_quality(variant, now=None):
    """Compute structured packaging quality gates, maintenance health, and runtime metrics.

    Aligns directly with NethServer/ns8-apps compliance checks and staleness
    semantics (stale when last stable release > 365 days ago and no active testing release).
    """
    ref_now = now or datetime.now(timezone.utc)
    checks = variant.get("checks") if isinstance(variant.get("checks"), dict) else {}

    ordered_keys = [k for k in QUALITY_CHECK_ORDER if k in checks]
    for k in sorted(checks.keys()):
        if k not in ordered_keys:
            ordered_keys.append(k)

    passed_checks = [k for k in ordered_keys if bool(checks.get(k))]
    missing_checks = [k for k in ordered_keys if not bool(checks.get(k))]
    total = len(ordered_keys)
    passed = len(passed_checks)
    percent = int(round((passed * 100.0) / total)) if total > 0 else 0

    if total == 0:
        grade = "unknown"
    elif passed == total:
        grade = "gold"
    elif percent >= 75:
        grade = "silver"
    else:
        grade = "basic"

    released_dt = _parse_iso_datetime(variant.get("released_at"))
    pushed_dt = _parse_iso_datetime(variant.get("pushed_at"))
    days_since_release = max(0, (ref_now - released_dt).days) if released_dt else None
    days_since_push = max(0, (ref_now - pushed_dt).days) if pushed_dt else None

    archived = bool(variant.get("archived", False))
    has_testing = bool(variant.get("testing"))
    is_stale = bool(
        not archived
        and days_since_release is not None
        and days_since_release > STALE_RELEASE_DAYS
        and not has_testing
    )

    if archived:
        activity_status = "archived"
    elif is_stale:
        activity_status = "stale"
    elif has_testing or (days_since_release is not None and days_since_release <= ACTIVE_RELEASE_DAYS):
        activity_status = "active"
    elif days_since_release is not None:
        activity_status = "maintained"
    elif days_since_push is not None:
        activity_status = "active" if days_since_push <= ACTIVE_RELEASE_DAYS else (
            "maintained" if days_since_push <= STALE_RELEASE_DAYS else "stale"
        )
    else:
        activity_status = "unknown"

    tech = variant.get("tech") if isinstance(variant.get("tech"), dict) else {}
    raw_authz = tech.get("authorizations") or []
    authz_list = (
        [a for a in raw_authz if isinstance(a, str) and a.strip() and a.strip() != "self:selfadm"]
        if isinstance(raw_authz, list)
        else []
    )
    images_list = tech.get("images") if isinstance(tech.get("images"), list) else []
    volumes_list = tech.get("volumes") if isinstance(tech.get("volumes"), list) else []
    try:
        tcp_ports = int(tech.get("tcp_ports") or 0)
    except Exception:
        tcp_ports = 0
    try:
        udp_ports = int(tech.get("udp_ports") or 0)
    except Exception:
        udp_ports = 0

    return {
        "passed": passed,
        "total": total,
        "percent": percent,
        "grade": grade,
        "passed_checks": passed_checks,
        "missing": missing_checks,
        "is_stale": is_stale,
        "activity_status": activity_status,
        "days_since_release": days_since_release,
        "days_since_push": days_since_push,
        "images_count": len(images_list),
        "volumes_count": len(volumes_list),
        "tcp_ports": tcp_ports,
        "udp_ports": udp_ports,
        "authorizations_count": len(authz_list),
    }


_NAT_SPLIT_RE = re.compile(r"(\d+)")


def _natural_filename_key(url):
    """Sort screenshot URLs naturally by basename (e.g. screen1, screen2, ..., screen10)."""
    try:
        path = urllib.parse.unquote(urllib.parse.urlparse(url).path)
    except Exception:
        path = str(url)
    base = path.rsplit("/", 1)[-1].lower()
    return [int(tok) if tok.isdigit() else tok for tok in _NAT_SPLIT_RE.split(base)]


def sanitize_asset_url(url):
    """Validate and safely percent-encode an external HTTP(S) asset URL (e.g. screenshot/logo)."""
    if not url or not isinstance(url, str):
        return ""
    raw = url.strip()
    if not raw or any(ord(ch) < 32 or ord(ch) == 127 for ch in raw):
        return ""
    try:
        parsed = urllib.parse.urlparse(raw)
        _ = parsed.port
    except Exception:
        return ""
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        return ""
    encoded_path = urllib.parse.quote(urllib.parse.unquote(parsed.path), safe="/:@!$&*+,;=-._~")
    encoded_query = urllib.parse.quote(urllib.parse.unquote(parsed.query), safe="=&/:@!$*+,;?-._~")
    return urllib.parse.urlunparse(
        (parsed.scheme.lower(), parsed.netloc, encoded_path, "", encoded_query, "")
    )


def normalize_screenshot_urls(raw_list):
    """Sanitize, deduplicate, and naturally sort a list of screenshot URLs."""
    if not isinstance(raw_list, list):
        return []
    seen = set()
    cleaned = []
    for item in raw_list:
        safe = sanitize_asset_url(item)
        if safe and safe not in seen:
            seen.add(safe)
            cleaned.append(safe)
    cleaned.sort(key=_natural_filename_key)
    return cleaned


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
    cve_index=None,
    repo_screenshots_by_source=None,
):
    """Build the enriched Community App Catalog view.

    When config['catalog_enabled'] is False, returns immediately with zero
    outbound network traffic. Never hard-blocks rootfull apps or CVE findings;
    flags them transparently for cluster administrator decision-making.
    """
    from . import cvescan

    result = {
        "enabled": bool(config["catalog_enabled"]),
        "url": config["catalog_url"],
        "default_url": config["default_catalog_url"],
        "subscription_is_active": bool(has_subscription),
        "leader_core_version": str(leader_core_version),
        "generated_at": None,
        "fetch_error": "",
        "quality_summary": {
            "total_apps": 0,
            "total_variants": 0,
            "gold": 0,
            "silver": 0,
            "basic": 0,
            "unknown": 0,
            "stale": 0,
            "archived": 0,
            "rootfull": 0,
            "rootless": 0,
            "cve_scanned": 0,
            "cve_clean": 0,
            "cve_with_kev": 0,
            "cve_with_critical": 0,
            "cve_with_high": 0,
            "cve_pending": 0,
        },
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
    forge_cve_url_map = cvescan.build_forge_url_map(cve_index) if cve_index else {}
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

        fcopy["cve"] = cvescan.lookup_forge_cve(
            cve_index,
            forge_id=fcopy["id"],
            repo_url=fcopy["url"],
            alt_url=fcopy["alt_url"],
            url_map=forge_cve_url_map,
        )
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
            cat_shots = normalize_screenshot_urls(vcopy.get("screenshots") or [])
            local_shots = (
                normalize_screenshot_urls((repo_screenshots_by_source or {}).get(source) or [])
                if source
                else []
            )
            # Prefer a richer screenshot set from an enabled cluster repository when catalog.json lags behind
            vcopy["screenshots"] = local_shots if len(local_shots) > len(cat_shots) else cat_shots
            if vcopy.get("logo"):
                vcopy["logo"] = sanitize_asset_url(vcopy["logo"])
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
            vcopy["quality"] = evaluate_variant_quality(vcopy)
            vcve = cvescan.lookup_app_cve(
                cve_index,
                source=source,
                developer=vcopy["developer"],
                module_id=vcopy.get("module_id") or app["id"],
            )
            if vcve is not None:
                repo_links = []
                for fid in raw_forges:
                    fg = forge_by_id.get(fid)
                    if not fg:
                        continue
                    fg_cve = fg.get("cve") or {}
                    repo_links.append(
                        {
                            "forge_id": fid,
                            "forge_name": fg["name"],
                            "url": fg["url"],
                            "configured": bool(fg["configured"]),
                            "enabled": bool(fg["enabled"]),
                            "local_name": fg.get("local_name"),
                            "report_url": fg_cve.get("report_url") or "",
                        }
                    )
                vcve["repo_links"] = repo_links
            vcopy["cve"] = vcve
            enriched_variants.append(vcopy)

        if not enriched_variants:
            continue
        acopy["name"] = str(app.get("name") or enriched_variants[0].get("name") or app["id"])
        acopy["variants"] = enriched_variants
        enriched_apps.append(acopy)

    summary = result["quality_summary"]
    summary["total_apps"] = len(enriched_apps)
    summary["total_variants"] = sum(len(a["variants"]) for a in enriched_apps)
    for app in enriched_apps:
        pv = app["variants"][0]
        q = pv.get("quality") or {}
        grade = q.get("grade", "unknown")
        if grade in ("gold", "silver", "basic", "unknown"):
            summary[grade] += 1
        if pv.get("archived"):
            summary["archived"] += 1
        elif q.get("is_stale"):
            summary["stale"] += 1
        if pv.get("rootfull"):
            summary["rootfull"] += 1
        else:
            summary["rootless"] += 1
        pcve = pv.get("cve")
        if isinstance(pcve, dict):
            pcounts = pcve.get("counts") or {}
            pstatus = pcve.get("status")
            if pstatus in ("scanned", "partial"):
                summary["cve_scanned"] += 1
            elif pstatus == "pending":
                summary["cve_pending"] += 1
            if pstatus == "scanned" and (pcounts.get("total") or 0) == 0:
                summary["cve_clean"] += 1
            if (pcounts.get("kev") or 0) > 0:
                summary["cve_with_kev"] += 1
            if (pcounts.get("CRITICAL") or 0) > 0:
                summary["cve_with_critical"] += 1
            if (pcounts.get("HIGH") or 0) > 0:
                summary["cve_with_high"] += 1

    generated_at = raw_catalog.get("generated_at")
    result["generated_at"] = generated_at if isinstance(generated_at, str) else None
    result["forges"] = enriched_forges
    result["apps"] = enriched_apps
    return result
