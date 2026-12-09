#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json
import sys
import urllib.parse

import agent

from . import catalog, state

CVE_CACHE_TTL = 3600
CVE_ERROR_TTL = 60
MAX_CVE_BYTES = 32 * 1024 * 1024
CVE_TIMEOUT = 15
CVE_INDEX_SCHEMA = 2
MAX_TOP_CVES = 8
MAX_IMAGES_PER_APP = 16

SEVERITY_ORDER = ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN")
SEVERITY_RANK = {
    "CRITICAL": 5,
    "HIGH": 4,
    "MEDIUM": 3,
    "LOW": 2,
    "UNKNOWN": 1,
    "NONE": 0,
}


def derive_dashboard_url(cve_url):
    """Derive the ns8-cveScan web dashboard base URL from a cve-report.json URL."""
    if not state.is_valid_catalog_url(cve_url):
        return ""
    parsed = urllib.parse.urlparse(cve_url)
    path = parsed.path or "/"
    if path.endswith(".json") or path.endswith(".gz"):
        base_path = path.rsplit("/", 1)[0] + "/"
    else:
        base_path = path.rstrip("/") + "/"
    return urllib.parse.urlunparse((parsed.scheme, parsed.netloc, base_path, "", "", ""))


def build_app_report_url(dashboard_url, developer, module_id, image_ref=None):
    """Build a direct deep link into the ns8-cveScan app detail page."""
    if not dashboard_url or not developer or not module_id:
        return ""
    dev_q = urllib.parse.quote(str(developer), safe="")
    mod_q = urllib.parse.quote(str(module_id), safe="")
    base = f"{dashboard_url.rstrip('/')}/#/app/{dev_q}/{mod_q}"
    if image_ref:
        return f"{base}?img={urllib.parse.quote(str(image_ref), safe='')}"
    return base


def build_forge_report_url(dashboard_url, forge_id, kev_only=False):
    """Build a direct deep link into the ns8-cveScan forge/repository view."""
    if not dashboard_url or not forge_id:
        return ""
    url = f"{dashboard_url.rstrip('/')}/#/apps?forge={urllib.parse.quote(str(forge_id), safe='')}"
    if kev_only:
        url += "&kev=1"
    return url


def build_cve_search_url(dashboard_url, cve_id):
    """Build a direct deep link into the ns8-cveScan search view for one CVE ID."""
    if not dashboard_url or not cve_id:
        return ""
    return f"{dashboard_url.rstrip('/')}/#/apps?q={urllib.parse.quote(str(cve_id), safe='')}"


def _safe_int(value):
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _safe_float(value):
    if value is None or value == "":
        return None
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return None


def _normalize_counts(raw):
    src = raw if isinstance(raw, dict) else {}
    crit = _safe_int(src.get("CRITICAL"))
    high = _safe_int(src.get("HIGH"))
    med = _safe_int(src.get("MEDIUM"))
    low = _safe_int(src.get("LOW"))
    unk = _safe_int(src.get("UNKNOWN"))
    total = _safe_int(src.get("total"))
    if total == 0 and (crit + high + med + low + unk) > 0:
        total = crit + high + med + low + unk
    return {
        "CRITICAL": crit,
        "HIGH": high,
        "MEDIUM": med,
        "LOW": low,
        "UNKNOWN": unk,
        "total": total,
        "unique_cves": _safe_int(src.get("unique_cves")),
        "fixable": _safe_int(src.get("fixable")),
        "kev": _safe_int(src.get("kev")),
    }


def _compute_max_severity(counts):
    for sev in SEVERITY_ORDER:
        if counts.get(sev, 0) > 0:
            return sev
    return "NONE"


def compute_risk_level(status, counts):
    """Classify an app/variant into a normalized security risk bucket."""
    c = counts if isinstance(counts, dict) else {}
    if _safe_int(c.get("kev")) > 0:
        return "kev"
    if _safe_int(c.get("CRITICAL")) > 0:
        return "critical"
    if _safe_int(c.get("HIGH")) > 0:
        return "high"
    if _safe_int(c.get("MEDIUM")) > 0:
        return "medium"
    if _safe_int(c.get("LOW")) > 0 or _safe_int(c.get("UNKNOWN")) > 0:
        return "low"
    if status == "scanned":
        return "clean"
    if status == "no_images":
        return "no_images"
    if status == "error":
        return "error"
    return "pending"


def _validate_raw_report(payload):
    return (
        isinstance(payload, dict)
        and isinstance(payload.get("apps"), list)
        and isinstance(payload.get("forges"), list)
    )


def _validate_compact_index(payload):
    return (
        isinstance(payload, dict)
        and payload.get("index_schema") == CVE_INDEX_SCHEMA
        and isinstance(payload.get("apps_by_source"), dict)
        and isinstance(payload.get("forges"), dict)
    )


def compact_cve_report(raw_report, cve_url):
    """Compact and index a full ns8-cveScan cve-report.json for fast Redis caching.

    Reduces multi-megabyte raw reports (20k+ CVE entries) into a lean ~300 KB
    lookup structure keyed by OCI source, developer/module_id, and forge ID/URL
    while preserving per-app severity totals, KEV alerts, per-image breakdowns,
    per-version scan summaries, and the top prioritized CVEs per app.
    """
    dashboard_url = derive_dashboard_url(cve_url)
    raw_cves = raw_report.get("cves") if isinstance(raw_report.get("cves"), dict) else {}
    raw_images = raw_report.get("images") if isinstance(raw_report.get("images"), dict) else {}

    forges_index = {}
    for forge in raw_report.get("forges") or []:
        if not isinstance(forge, dict) or not isinstance(forge.get("id"), str) or not forge["id"]:
            continue
        fid = forge["id"]
        norm_url = state.normalize_repo_url(forge.get("url")) if state.is_valid_repo_url(forge.get("url")) else ""
        norm_alt = state.normalize_repo_url(forge.get("alt_url")) if state.is_valid_repo_url(forge.get("alt_url")) else None
        homepage = str(forge.get("homepage") or "")
        forges_index[fid] = {
            "forge_id": fid,
            "name": str(forge.get("name") or fid),
            "kind": str(forge.get("kind") or "community"),
            "url": norm_url,
            "alt_url": norm_alt,
            "homepage": homepage if state.is_valid_repo_url(homepage) else "",
            "repodata_status": str(forge.get("repodata_status") or "unknown"),
            "app_count": _safe_int(forge.get("app_count")),
            "apps_total": 0,
            "apps_scanned": 0,
            "apps_partial": 0,
            "apps_pending": 0,
            "apps_clean": 0,
            "apps_with_critical": 0,
            "apps_with_high": 0,
            "apps_with_kev": 0,
            "counts": {
                "CRITICAL": 0,
                "HIGH": 0,
                "MEDIUM": 0,
                "LOW": 0,
                "UNKNOWN": 0,
                "total": 0,
                "fixable": 0,
                "kev": 0,
            },
            "max_severity": "NONE",
            "report_url": build_forge_report_url(dashboard_url, fid),
            "kev_report_url": build_forge_report_url(dashboard_url, fid, kev_only=True),
        }

    apps_by_source = {}
    dev_mod_to_source = {}
    apps_by_dev_mod = {}

    for app in raw_report.get("apps") or []:
        if not isinstance(app, dict):
            continue
        source = str(app.get("source") or "").strip()
        module_id = str(app.get("module_id") or app.get("id") or "").strip()
        developer = str(app.get("developer") or "").strip()
        if not source and not module_id:
            continue

        status = str(app.get("status") or "pending")
        counts = _normalize_counts(app.get("counts"))
        max_cvss = _safe_float(app.get("max_cvss"))
        max_sev = str(app.get("max_severity") or _compute_max_severity(counts)).upper()
        if max_sev not in SEVERITY_RANK:
            max_sev = _compute_max_severity(counts)
        risk_level = compute_risk_level(status, counts)

        kev_ids = [
            str(cid) for cid in (app.get("kev_cve_ids") or []) if isinstance(cid, str) and cid.strip()
        ]
        app_forges = [str(f) for f in (app.get("forges") or []) if isinstance(f, str) and f.strip()]

        # Compact per-image breakdown & collect unique CVE IDs for top-CVE preview
        image_refs = [str(r) for r in (app.get("images") or []) if isinstance(r, str) and r.strip()]
        images_out = []
        img_scanned = 0
        img_pending = 0
        img_error = 0
        app_cve_ids = set(kev_ids)
        latest_scanned_at = None

        for ref in image_refs:
            raw_img = raw_images.get(ref) if isinstance(raw_images.get(ref), dict) else {}
            istatus = str(raw_img.get("status") or "pending")
            if istatus == "scanned":
                img_scanned += 1
            elif istatus == "error":
                img_error += 1
            else:
                img_pending += 1

            iscanned_at = raw_img.get("scanned_at")
            if isinstance(iscanned_at, str) and iscanned_at:
                if latest_scanned_at is None or iscanned_at > latest_scanned_at:
                    latest_scanned_at = iscanned_at

            for cid in raw_img.get("cve_ids") or []:
                if isinstance(cid, str) and cid:
                    app_cve_ids.add(cid)

            if len(images_out) < MAX_IMAGES_PER_APP:
                icounts = _normalize_counts(raw_img.get("counts"))
                images_out.append(
                    {
                        "ref": ref,
                        "os": str(raw_img.get("os") or ""),
                        "status": istatus,
                        "scanned_at": iscanned_at if isinstance(iscanned_at, str) else None,
                        "counts": {
                            "CRITICAL": icounts["CRITICAL"],
                            "HIGH": icounts["HIGH"],
                            "MEDIUM": icounts["MEDIUM"],
                            "LOW": icounts["LOW"],
                            "UNKNOWN": icounts["UNKNOWN"],
                            "total": icounts["total"],
                            "fixable": icounts["fixable"],
                            "kev": icounts["kev"],
                        },
                        "report_url": build_app_report_url(dashboard_url, developer, module_id, image_ref=ref),
                    }
                )

        # Build prioritized Top-N CVE list (KEV first, then CRITICAL > HIGH > MEDIUM > LOW, then CVSS desc)
        cve_candidates = []
        kev_set = {k.upper() for k in kev_ids}
        for cid in app_cve_ids:
            meta = raw_cves.get(cid) if isinstance(raw_cves.get(cid), dict) else None
            if meta is None:
                continue
            sev = str(meta.get("severity") or "UNKNOWN").upper()
            if sev not in SEVERITY_RANK:
                sev = "UNKNOWN"
            is_kev = bool(meta.get("kev")) or (cid.upper() in kev_set)
            cvss = _safe_float(meta.get("cvss_score"))
            cve_candidates.append(
                (
                    1 if is_kev else 0,
                    SEVERITY_RANK.get(sev, 0),
                    cvss if cvss is not None else -1.0,
                    cid,
                    meta,
                    sev,
                    is_kev,
                    cvss,
                )
            )

        cve_candidates.sort(key=lambda item: (-item[0], -item[1], -item[2], item[3]))
        top_cves = []
        for _, _, _, cid, meta, sev, is_kev, cvss in cve_candidates[:MAX_TOP_CVES]:
            raw_title = str(meta.get("title") or "").strip()
            if len(raw_title) > 160:
                raw_title = raw_title[:157].rstrip() + "..."
            prim_url = str(meta.get("primary_url") or "")
            if not state.is_valid_repo_url(prim_url):
                prim_url = ""
            top_cves.append(
                {
                    "id": cid,
                    "severity": sev,
                    "cvss_score": cvss,
                    "title": raw_title,
                    "primary_url": prim_url,
                    "kev": is_kev,
                    "kev_ransomware": str(meta.get("kev_ransomware") or ""),
                    "report_url": build_cve_search_url(dashboard_url, cid),
                }
            )

        versions_out = []
        for ver in app.get("versions_scanned") or []:
            if not isinstance(ver, dict) or not ver.get("tag"):
                continue
            vcounts = _normalize_counts(ver.get("counts"))
            vstatus = str(ver.get("status") or "pending")
            vmax = str(ver.get("max_severity") or _compute_max_severity(vcounts)).upper()
            if vmax not in SEVERITY_RANK:
                vmax = _compute_max_severity(vcounts)
            versions_out.append(
                {
                    "tag": str(ver["tag"]),
                    "channel": str(ver.get("channel") or "stable"),
                    "status": vstatus,
                    "image_count": len(ver.get("images") or []),
                    "counts": vcounts,
                    "max_cvss": _safe_float(ver.get("max_cvss")),
                    "max_severity": vmax,
                    "risk_level": compute_risk_level(vstatus, vcounts),
                }
            )

        app_record = {
            "module_id": module_id,
            "developer": developer,
            "source": source,
            "forges": app_forges,
            "scanned_version": str(app.get("scanned_version") or "") or None,
            "scanned_at": latest_scanned_at,
            "status": status,
            "risk_level": risk_level,
            "max_severity": max_sev,
            "max_cvss": max_cvss,
            "counts": counts,
            "images_total": len(image_refs),
            "images_scanned": img_scanned,
            "images_pending": img_pending,
            "images_error": img_error,
            "images": images_out,
            "versions_scanned": versions_out,
            "kev_cve_ids": kev_ids[:25],
            "top_cves": top_cves,
            "report_url": build_app_report_url(dashboard_url, developer, module_id),
        }

        if source:
            src_key = source.lower()
            apps_by_source[src_key] = app_record
            if developer and module_id:
                dev_mod_to_source[f"{developer.lower()}/{module_id.lower()}"] = src_key
        elif developer and module_id:
            apps_by_dev_mod[f"{developer.lower()}/{module_id.lower()}"] = app_record

        # Roll up per-forge statistics so every repository shows its CVE posture
        for fid in app_forges:
            fg = forges_index.get(fid)
            if not fg:
                continue
            fg["apps_total"] += 1
            if status == "scanned":
                fg["apps_scanned"] += 1
                if counts["total"] == 0:
                    fg["apps_clean"] += 1
            elif status == "partial":
                fg["apps_partial"] += 1
            elif status == "pending":
                fg["apps_pending"] += 1
            if counts["CRITICAL"] > 0:
                fg["apps_with_critical"] += 1
            if counts["HIGH"] > 0:
                fg["apps_with_high"] += 1
            if counts["kev"] > 0:
                fg["apps_with_kev"] += 1
            for k in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "UNKNOWN", "total", "fixable", "kev"):
                fg["counts"][k] += counts[k]

    for fg in forges_index.values():
        fg["max_severity"] = _compute_max_severity(fg["counts"])
        if fg["apps_with_kev"] > 0:
            fg["risk_level"] = "kev"
        elif fg["apps_with_critical"] > 0:
            fg["risk_level"] = "critical"
        elif fg["apps_with_high"] > 0:
            fg["risk_level"] = "high"
        elif fg["counts"]["MEDIUM"] > 0:
            fg["risk_level"] = "medium"
        elif fg["counts"]["LOW"] > 0 or fg["counts"]["UNKNOWN"] > 0:
            fg["risk_level"] = "low"
        elif fg["apps_scanned"] > 0 and fg["counts"]["total"] == 0:
            fg["risk_level"] = "clean"
        else:
            fg["risk_level"] = "pending"

    raw_scanner = raw_report.get("scanner") if isinstance(raw_report.get("scanner"), dict) else {}
    raw_summary = raw_report.get("summary") if isinstance(raw_report.get("summary"), dict) else {}

    return {
        "index_schema": CVE_INDEX_SCHEMA,
        "schema_version": str(raw_report.get("schema_version") or ""),
        "generated_at": raw_report.get("generated_at") if isinstance(raw_report.get("generated_at"), str) else None,
        "dashboard_url": dashboard_url,
        "scanner": {
            "tool": str(raw_scanner.get("tool") or "trivy"),
            "version": str(raw_scanner.get("version") or ""),
            "db_updated_at": raw_scanner.get("db_updated_at") if isinstance(raw_scanner.get("db_updated_at"), str) else None,
            "kev_enabled": bool(raw_scanner.get("kev_enabled", True)),
        },
        "summary": {
            "forges_total": _safe_int(raw_summary.get("forges_total")) or len(forges_index),
            "apps_total": _safe_int(raw_summary.get("apps_total")) or len(apps_by_source),
            "variants_total": _safe_int(raw_summary.get("variants_total")) or len(apps_by_source),
            "images_total": _safe_int(raw_summary.get("images_total")),
            "images_scanned": _safe_int(raw_summary.get("images_scanned")),
            "images_pending": _safe_int(raw_summary.get("images_pending")),
            "images_failed": _safe_int(raw_summary.get("images_failed")),
            "apps_with_critical": _safe_int(raw_summary.get("apps_with_critical")),
            "apps_with_high": _safe_int(raw_summary.get("apps_with_high")),
            "apps_with_kev": _safe_int(raw_summary.get("apps_with_kev")),
            "apps_clean": _safe_int(raw_summary.get("apps_clean")),
            "apps_incomplete": _safe_int(raw_summary.get("apps_incomplete")),
            "unique_cves": _safe_int(raw_summary.get("unique_cves")),
            "unique_kev_cves": _safe_int(raw_summary.get("unique_kev_cves")),
            "severity_totals": {
                sev: _safe_int((raw_summary.get("severity_totals") or {}).get(sev))
                for sev in SEVERITY_ORDER
            },
            "fixable_totals": {
                sev: _safe_int((raw_summary.get("fixable_totals") or {}).get(sev))
                for sev in SEVERITY_ORDER
            },
        },
        "forges": forges_index,
        "apps_by_source": apps_by_source,
        "dev_mod_to_source": dev_mod_to_source,
        "apps_by_dev_mod": apps_by_dev_mod,
    }


def fetch_cve_index(rdb, url, force_refresh=False, module_id=None):
    """Fetch, compact, and cache the ns8-cveScan JSON index in module/<id>/cve_cache."""
    cache_key = state.key_cve_cache(module_id)
    if not force_refresh:
        hcache = rdb.hgetall(cache_key) or {}
        if hcache.get("url") == url:
            if hcache.get("error"):
                return None, hcache.get("error_message") or "cve_unreachable"
            cached_data = hcache.get("data")
            if cached_data:
                try:
                    parsed = json.loads(cached_data)
                    if _validate_compact_index(parsed):
                        return parsed, ""
                except Exception as ex:
                    print(agent.SD_WARNING + "Invalid cached CVE index JSON:", ex, file=sys.stderr)

    try:
        with catalog.get_http_session() as osession:
            raw_text, updated = catalog.http_get_bounded(
                osession,
                url,
                max_bytes=MAX_CVE_BYTES,
                timeout=CVE_TIMEOUT,
                require_https=True,
            )
        parsed_raw = json.loads(raw_text)
        if not _validate_raw_report(parsed_raw):
            raise ValueError("invalid_cve_report_format")
        compact = compact_cve_report(parsed_raw, url)
        compact_text = json.dumps(compact, separators=(",", ":"))
    except Exception as ex:
        err_msg = str(ex) or "cve_unreachable"
        print(agent.SD_WARNING + f"Fetching CVE report {url}:", ex, file=sys.stderr)
        rdb.delete(cache_key)
        rdb.hset(
            cache_key,
            mapping={
                "error": "1",
                "url": url,
                "error_message": err_msg,
            },
        )
        rdb.expire(cache_key, CVE_ERROR_TTL)
        return None, err_msg

    rdb.delete(cache_key)
    rdb.hset(
        cache_key,
        mapping={
            "data": compact_text,
            "url": url,
            "updated": updated,
        },
    )
    rdb.expire(cache_key, CVE_CACHE_TTL)
    return compact, ""


def build_cve_context(rdb, config, force_refresh=False, module_id=None):
    """Build the top-level CVE metadata block and return (cve_meta, cve_index_or_none).

    When config['cve_enabled'] is False, returns immediately with zero outbound HTTP calls.
    """
    enabled = bool(config.get("cve_enabled", True))
    url = str(config.get("cve_url") or state.DEFAULT_CVE_URL)
    default_url = str(config.get("default_cve_url") or state.DEFAULT_CVE_URL)
    dashboard_url = derive_dashboard_url(url)

    meta = {
        "enabled": enabled,
        "url": url,
        "default_url": default_url,
        "dashboard_url": dashboard_url,
        "schema_version": "",
        "generated_at": None,
        "fetch_error": "",
        "scanner": None,
        "summary": None,
    }
    if not enabled:
        return meta, None

    index, err = fetch_cve_index(rdb, url, force_refresh=force_refresh, module_id=module_id)
    if index is None:
        meta["fetch_error"] = err or "cve_unreachable"
        return meta, None

    meta["schema_version"] = index.get("schema_version") or ""
    meta["generated_at"] = index.get("generated_at")
    meta["dashboard_url"] = index.get("dashboard_url") or dashboard_url
    meta["scanner"] = index.get("scanner")
    meta["summary"] = index.get("summary")
    return meta, index


def build_forge_url_map(cve_index):
    """Map normalized repository URLs (primary + alt_url) to forge CVE summary records."""
    if not cve_index:
        return {}
    url_map = {}
    for fg in (cve_index.get("forges") or {}).values():
        for candidate in (fg.get("url"), fg.get("alt_url")):
            norm = state.normalize_repo_url(candidate)
            if norm and norm not in url_map:
                url_map[norm] = fg
    return url_map


def lookup_forge_cve(cve_index, forge_id=None, repo_url=None, alt_url=None, url_map=None):
    """Look up forge-level CVE aggregation by forge_id or repository URL."""
    if not cve_index:
        return None
    forges = cve_index.get("forges") or {}
    if forge_id and forge_id in forges:
        return dict(forges[forge_id])
    umap = url_map if url_map is not None else build_forge_url_map(cve_index)
    for candidate in (repo_url, alt_url):
        norm = state.normalize_repo_url(candidate)
        if norm and norm in umap:
            return dict(umap[norm])
        # Map official subscription mirror directly to the official 'nethserver' forge scan
        if norm:
            try:
                host = (urllib.parse.urlparse(norm).hostname or "").lower()
            except Exception:
                host = ""
            if host == "subscription.nethserver.com" and "nethserver" in forges:
                return dict(forges["nethserver"])
    return None


def lookup_app_cve(cve_index, source=None, developer=None, module_id=None, installed_version=None):
    """Look up compact CVE scan data for an app/variant or installed instance."""
    if not cve_index:
        return None
    rec = None
    apps_by_source = cve_index.get("apps_by_source") or {}
    src = str(source or "").strip().lower()
    if src:
        rec = apps_by_source.get(src)
    if rec is None and developer and module_id:
        key = f"{str(developer).strip().lower()}/{str(module_id).strip().lower()}"
        mapped_src = (cve_index.get("dev_mod_to_source") or {}).get(key)
        if mapped_src:
            rec = apps_by_source.get(mapped_src)
        if rec is None:
            rec = (cve_index.get("apps_by_dev_mod") or {}).get(key)
    if rec is None:
        return None

    out = dict(rec)
    if installed_version:
        iv = str(installed_version).strip()
        matched_ver = None
        for vrec in out.get("versions_scanned") or []:
            if str(vrec.get("tag") or "") == iv:
                matched_ver = vrec
                break
        if matched_ver is not None:
            out["version_match"] = "exact"
            out["matched_version"] = iv
            out["counts"] = dict(matched_ver["counts"])
            out["status"] = matched_ver["status"]
            out["max_severity"] = matched_ver["max_severity"]
            out["max_cvss"] = matched_ver["max_cvss"]
            out["risk_level"] = matched_ver["risk_level"]
        else:
            out["version_match"] = "latest"
            out["matched_version"] = out.get("scanned_version")
    return out


def lookup_version_cve_map(cve_index, source):
    """Return {tag: compact_version_cve_dict} for an OCI source."""
    if not cve_index or not source:
        return {}
    rec = (cve_index.get("apps_by_source") or {}).get(str(source).strip().lower())
    if not rec:
        return {}
    return {str(v["tag"]): v for v in (rec.get("versions_scanned") or []) if v.get("tag")}
