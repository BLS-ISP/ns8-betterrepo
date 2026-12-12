#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

from concurrent.futures import ThreadPoolExecutor, as_completed
import copy
import hashlib
import json
import os
import sys
import urllib.parse

import agent
import semver

from . import catalog, cvescan, state

REPODATA_CACHE_TTL = 3600
REPODATA_ERROR_TTL = 60
MAX_REPODATA_BYTES = 10 * 1024 * 1024
REPODATA_TIMEOUT = 10


def _urljoin(base_path, *args):
    parts = [base_path]
    for arg in args:
        parts.append(urllib.parse.quote(str(arg)))
    return "/".join(part.strip("/") for part in parts)


def _resolve_repo_asset_url(repo_url, pkg_id, raw_asset):
    if not isinstance(raw_asset, str) or not raw_asset.strip():
        return ""
    stripped = raw_asset.strip()
    if stripped.startswith(("http://", "https://")):
        return catalog.sanitize_asset_url(stripped)
    return catalog.sanitize_asset_url(_urljoin(repo_url, pkg_id, stripped))


def parse_version_safe(tag, fallback=None):
    try:
        return semver.Version.parse(str(tag))
    except Exception:
        return fallback if fallback is not None else semver.Version(0)


def tag_is_stable(tag):
    try:
        return not bool(semver.Version.parse(str(tag)).prerelease)
    except Exception:
        return False


def split_image_url(image_url):
    """Split an OCI image reference into (source, tag_or_digest) safely."""
    raw = str(image_url or "").strip()
    if not raw:
        return "", ""
    if "@" in raw:
        source, digest = raw.split("@", 1)
        return source, digest
    last_slash = raw.rfind("/")
    last_colon = raw.rfind(":")
    if last_colon > last_slash:
        return raw[:last_colon], raw[last_colon + 1 :]
    return raw, "latest"


def has_subscription(rdb):
    provider = rdb.hget("cluster/subscription", "provider")
    return provider in ("nscom", "nsent")


def get_leader_node_id(rdb):
    leader_id = rdb.hget("cluster/environment", "NODE_ID")
    if leader_id:
        return str(leader_id)
    return str(os.environ.get("NODE_ID", "1"))


def _read_local_core_tag():
    try:
        core_env = agent.read_envfile("/etc/nethserver/core.env")
        _, tag = split_image_url(core_env.get("CORE_IMAGE", ""))
        return tag or "999.0.0"
    except Exception:
        return "999.0.0"


def get_node_core_tags(rdb):
    """Collect core image tag for every known node from Redis node/*/environment."""
    node_ids = set()
    for node_id in (rdb.hvals("cluster/module_node") or []):
        if node_id:
            node_ids.add(str(node_id))
    for key in rdb.scan_iter("node/*/environment"):
        parts = key.split("/")
        if len(parts) == 3 and parts[1]:
            node_ids.add(parts[1])
    leader_id = get_leader_node_id(rdb)
    if leader_id:
        node_ids.add(leader_id)

    tags = {}
    local_node = str(os.environ.get("NODE_ID", ""))
    for nid in node_ids:
        image_url = rdb.hget(f"node/{nid}/environment", "IMAGE_URL")
        if image_url:
            _, vtag = split_image_url(image_url)
            tags[nid] = vtag or "0.0.0"
        elif nid == local_node:
            tags[nid] = _read_local_core_tag()
        else:
            tags[nid] = "0.0.0"
    return tags


def get_node_core_versions(rdb):
    tags = get_node_core_tags(rdb)
    versions = {}
    for nid, tag in tags.items():
        try:
            versions[nid] = semver.Version.parse(tag)
        except Exception:
            versions[nid] = semver.Version(999)
    return versions


def get_leader_core_version(rdb, node_core_versions=None):
    leader_id = get_leader_node_id(rdb)
    versions = node_core_versions if node_core_versions is not None else get_node_core_versions(rdb)
    if leader_id in versions:
        return versions[leader_id]
    try:
        return semver.Version.parse(_read_local_core_tag())
    except Exception:
        return semver.Version(999)


def list_nodes(rdb, node_core_versions=None):
    """Return cluster nodes sorted by integer node ID."""
    leader_id = get_leader_node_id(rdb)
    node_versions = node_core_versions if node_core_versions is not None else get_node_core_versions(rdb)
    nodes = []
    for nid, ver in node_versions.items():
        try:
            int_id = int(nid)
        except ValueError:
            continue
        flags = set(rdb.smembers(f"node/{nid}/flags") or [])
        nodes.append(
            {
                "node_id": int_id,
                "ui_name": rdb.get(f"node/{nid}/ui_name") or "",
                "core_version": str(ver),
                "is_leader": nid == leader_id,
                "nomodules": "nomodules" in flags,
            }
        )
    nodes.sort(key=lambda n: n["node_id"])
    return nodes


def list_configured_repositories(rdb, module_id=None):
    """Return all configured cluster repositories sorted by (priority, name) descending."""
    overrides = state.get_repo_priorities(rdb, module_id=module_id)
    repos = []
    for krepo in rdb.scan_iter("cluster/repository/*"):
        nrepo = krepo.removeprefix("cluster/repository/")
        rhash = rdb.hgetall(krepo) or {}
        url = (rhash.get("url") or "").strip()
        if not url:
            continue
        prio, has_custom = state.get_effective_repo_priority(nrepo, rhash, overrides)
        default_prio = state.default_repository_priority(nrepo, url)
        repos.append(
            {
                "name": nrepo,
                "url": state.normalize_repo_url(url),
                "status": rhash.get("status", "0") == "1",
                "testing": rhash.get("testing", "0") == "1",
                "priority": prio,
                "default_priority": default_prio,
                "has_custom_priority": has_custom,
                "tier": state.classify_repository_tier(nrepo, url),
                "app_count": 0,
                "fetch_error": "",
            }
        )
    repos.sort(key=lambda item: (item["priority"], item["name"]), reverse=True)
    return repos


def _parse_repository_metadata(repo_name, repo_url, repo_updated, raw_json):
    try:
        repodata = json.loads(raw_json)
    except Exception as ex:
        print(
            agent.SD_WARNING + f"Unable to parse metadata of repository {repo_name} at {repo_url}: {ex}",
            file=sys.stderr,
        )
        return []
    if not isinstance(repodata, list):
        return []
    try:
        authority = (urllib.parse.urlparse(repo_url).hostname or "").lower()
    except Exception:
        authority = ""

    modules = []
    for raw_pkg in repodata:
        if not isinstance(raw_pkg, dict) or not raw_pkg.get("source") or not raw_pkg.get("id"):
            continue
        pkg = dict(raw_pkg)
        pkg["repository"] = repo_name
        pkg["repository_updated"] = repo_updated or ""
        pkg["repository_authority"] = authority
        pkg["logo"] = _resolve_repo_asset_url(repo_url, pkg["id"], pkg.get("logo"))
        screenshots = []
        for s in pkg.get("screenshots") or []:
            resolved = _resolve_repo_asset_url(repo_url, pkg["id"], s)
            if resolved:
                screenshots.append(resolved)
        pkg["screenshots"] = catalog.normalize_screenshot_urls(screenshots)
        if not isinstance(pkg.get("description"), dict):
            pkg["description"] = {}
        if not isinstance(pkg.get("categories"), list):
            pkg["categories"] = []
        if not isinstance(pkg.get("authors"), list):
            pkg["authors"] = []
        if not isinstance(pkg.get("docs"), dict):
            pkg["docs"] = {}
        code_url = str(pkg["docs"].get("code_url") or "")
        if code_url.startswith("https://github.com/") and "relnotes_url" not in pkg["docs"]:
            pkg["docs"]["relnotes_url"] = f"{code_url.rstrip('/')}/releases"
        versions = [v for v in (pkg.get("versions") or []) if isinstance(v, dict) and v.get("tag")]
        versions.sort(key=lambda v: parse_version_safe(v["tag"]), reverse=True)
        pkg["versions"] = versions
        modules.append(pkg)
    return modules


def _fetch_repository_modules(
    rdb, repo_name, repo_url, force_refresh=False, module_id=None, hsubscription=None
):
    """Fetch and cache repodata.json for one enabled repository in module/<id>/repodata_cache/<repo>."""
    cache_key = state.key_repodata_cache(repo_name, module_id=module_id)
    if not force_refresh:
        hcache = rdb.hgetall(cache_key) or {}
        if hcache.get("url") == repo_url:
            if hcache.get("error"):
                return [], hcache.get("error_message") or "repository_unreachable"
            cached_data = hcache.get("data")
            if cached_data:
                mods = _parse_repository_metadata(
                    repo_name, repo_url, hcache.get("updated", ""), cached_data
                )
                return mods, ""

    repodata_url = _urljoin(repo_url, "repodata.json")
    sub = hsubscription if hsubscription is not None else (rdb.hgetall("cluster/subscription") or None)
    require_https = urllib.parse.urlparse(repodata_url).scheme == "https"
    try:
        with catalog.get_http_session() as osession:
            if (
                sub
                and sub.get("system_id")
                and sub.get("auth_token")
                and repodata_url.startswith("https://subscription.nethserver.com/")
            ):
                osession.auth = (
                    sub["system_id"],
                    hashlib.sha256(sub["auth_token"].encode()).hexdigest(),
                )
            raw_text, updated = catalog.http_get_bounded(
                osession,
                repodata_url + "?view=latest",
                max_bytes=MAX_REPODATA_BYTES,
                timeout=REPODATA_TIMEOUT,
                require_https=require_https,
            )
        mods = _parse_repository_metadata(repo_name, repo_url, updated, raw_text)
    except Exception as ex:
        err_msg = str(ex) or "repository_unreachable"
        print(agent.SD_WARNING + f"Fetching {repodata_url}: {ex}", file=sys.stderr)
        rdb.delete(cache_key)
        rdb.hset(
            cache_key,
            mapping={
                "error": "1",
                "url": repo_url,
                "error_message": err_msg,
            },
        )
        rdb.expire(cache_key, REPODATA_ERROR_TTL)
        return [], err_msg

    rdb.delete(cache_key)
    rdb.hset(
        cache_key,
        mapping={
            "data": raw_text,
            "url": repo_url,
            "updated": updated,
        },
    )
    rdb.expire(cache_key, REPODATA_CACHE_TTL)
    return mods, ""


def _min_core_ok(modver, core_version):
    try:
        min_core = semver.Version.parse((modver.get("labels") or {}).get("org.nethserver.min-core", ""))
    except Exception:
        return True
    return core_version >= min_core


def _is_version_rootfull(modver):
    return str((modver.get("labels") or {}).get("org.nethserver.rootfull", "0")) == "1"


def _evaluate_repo_offer(pkg, repo_info, leader_core_version, has_sub):
    """Evaluate one repository's offer for a package.

    Preserves all min-core compatible versions (both stable and testing flagged)
    and NEVER hard-blocks rootfull apps — instead annotates rootfull and
    subscription_rootfull_warning so cluster administrators decide explicitly.
    """
    raw_versions = list(pkg.get("versions") or [])
    is_core_module = any(
        "core_module" in str((v.get("labels") or {}).get("org.nethserver.flags", "")).split()
        for v in raw_versions
    )
    is_account_provider = any(
        "account_provider" in str((v.get("labels") or {}).get("org.nethserver.flags", "")).split()
        for v in raw_versions
    )

    cert_level = catalog.calc_certification_level(
        pkg.get("repository_authority", ""),
        pkg.get("source", ""),
        has_subscription=has_sub,
    )

    all_compat_versions = []
    stable_compat_versions = []
    for v in raw_versions:
        if not _min_core_ok(v, leader_core_version):
            continue
        is_stable = tag_is_stable(v["tag"])
        is_rf = _is_version_rootfull(v)
        v_copy = {
            "tag": v["tag"],
            "testing": not is_stable,
            "rootfull": is_rf,
            "subscription_rootfull_warning": bool(has_sub and is_rf and cert_level < 3),
            "labels": v.get("labels") or {},
        }
        all_compat_versions.append(v_copy)
        if is_stable:
            stable_compat_versions.append(v_copy)

    effective_versions = all_compat_versions if repo_info["testing"] else stable_compat_versions
    no_version_reason = None
    if not effective_versions:
        if not raw_versions:
            no_version_reason = {
                "message": "no_app_version",
                "params": {"app_name": pkg.get("name", ""), "app_repository": repo_info["name"]},
            }
        elif not all_compat_versions:
            min_reqs = []
            for v in raw_versions:
                mc = (v.get("labels") or {}).get("org.nethserver.min-core")
                if mc:
                    try:
                        min_reqs.append(semver.Version.parse(mc))
                    except Exception:
                        pass
            no_version_reason = {
                "message": "core_version_too_low",
                "params": {
                    "core_cur": str(leader_core_version),
                    "core_min": str(min(min_reqs)) if min_reqs else "0.0.0",
                },
            }
        else:
            no_version_reason = {
                "message": "testing_only",
                "params": {"app_name": pkg.get("name", ""), "app_repository": repo_info["name"]},
            }

    top_ver = effective_versions[0] if effective_versions else (all_compat_versions[0] if all_compat_versions else None)
    is_rootfull = bool(top_ver["rootfull"]) if top_ver else False
    sub_rf_warning = bool(has_sub and is_rootfull and cert_level < 3)

    offer = {
        "name": repo_info["name"],
        "priority": repo_info["priority"],
        "testing": bool(repo_info["testing"]),
        "tier": repo_info["tier"],
        "certification_level": cert_level,
        "rootfull": is_rootfull,
        "subscription_rootfull_warning": sub_rf_warning,
        "versions": effective_versions,
        "all_versions": all_compat_versions,
    }
    if no_version_reason is not None:
        offer["no_version_reason"] = no_version_reason
    return offer, is_core_module, is_account_provider


def resolve_effective_repo(pinned_repo, available_repo_names, primary_repo, has_sub):
    """Resolve (effective_repo_name, repository_missing) for an installed instance.

    Maps official repo transitions seamlessly:
    - default -> subscription when a subscription is active
    - subscription -> default after a subscription ends
    Never falls back to another repository when an explicit pin is unavailable.
    """
    if pinned_repo:
        if pinned_repo in available_repo_names:
            return pinned_repo, False
        if pinned_repo == "default" and has_sub and "subscription" in available_repo_names:
            return "subscription", False
        if pinned_repo == "subscription" and not has_sub and "default" in available_repo_names:
            return "default", False
        return None, True
    if primary_repo and primary_repo != "__local__" and primary_repo in available_repo_names:
        return primary_repo, False
    return None, False


def compute_instance_update_candidates(
    raw_versions,
    current_version,
    current_core,
    version_track,
    repo_testing,
    cert_level,
    has_sub,
):
    """Evaluate all semver-greater, min-from/min-core-compatible upgrade targets."""
    update_candidate = None
    testing_update_candidate = None
    available_versions = []
    for aver in raw_versions:
        try:
            available_version = semver.Version.parse(str(aver["tag"]))
        except Exception:
            continue
        if available_version <= current_version:
            continue
        labels = aver.get("labels") or {}
        try:
            min_from = semver.Version.parse(str(labels.get("org.nethserver.min-from", "")))
        except Exception:
            min_from = semver.Version(0)
        if current_version < min_from:
            continue
        try:
            min_core = semver.Version.parse(str(labels.get("org.nethserver.min-core", "")))
        except Exception:
            min_core = semver.Version(0)
        if current_core < min_core:
            continue

        is_testing = bool(available_version.prerelease)
        is_rf = _is_version_rootfull(aver)
        in_track = (not version_track) or state.version_matches_track(available_version, version_track)
        raw_tag = str(aver["tag"])
        available_versions.append(
            {
                "tag": raw_tag,
                "testing": is_testing,
                "in_track": in_track,
                "rootfull": is_rf,
                "subscription_rootfull_warning": bool(has_sub and is_rf and cert_level < 3),
                "min_core": str(labels.get("org.nethserver.min-core", "")),
                "min_from": str(labels.get("org.nethserver.min-from", "")),
            }
        )
        if not in_track:
            continue
        if update_candidate is None and (repo_testing or not is_testing):
            update_candidate = raw_tag
        if testing_update_candidate is None and is_testing:
            testing_update_candidate = raw_tag
    return update_candidate, testing_update_candidate, available_versions


def list_installed_instances(rdb, skip_core_modules=True):
    """Return installed module instances grouped by image source."""
    installed = {}
    hmodules = rdb.hgetall("cluster/module_node") or {}
    hnode_names = {}
    for node_id in set(hmodules.values()):
        hnode_names[node_id] = rdb.get(f"node/{node_id}/ui_name") or ""

    for module_id, node_id in sorted(hmodules.items()):
        try:
            mflags = sorted(rdb.smembers(f"module/{module_id}/flags") or [])
            if skip_core_modules and "core_module" in mflags:
                continue
            menv = rdb.hgetall(f"module/{module_id}/environment") or {}
            image_url = menv.get("IMAGE_URL", "")
            if not image_url or "/" not in image_url:
                continue
            msource, mtag = split_image_url(image_url)
            hinstance = {
                "id": module_id,
                "source": msource,
                "version": mtag,
                "module": msource.rsplit("/", 1)[1],
                "ui_name": rdb.get(f"module/{module_id}/ui_name") or "",
                "ui_note": rdb.get(f"module/{module_id}/ui_note") or "",
                "node": str(node_id),
                "node_ui_name": hnode_names.get(node_id, ""),
                "digest": menv.get("IMAGE_DIGEST", ""),
                "flags": mflags,
            }
            installed.setdefault(msource, []).append(hinstance)
        except Exception as ex:
            print(agent.SD_ERR + f"Cannot fetch {module_id} attributes: {ex}", file=sys.stderr)
            continue

    for instances in installed.values():
        instances.sort(key=lambda inst: (parse_version_safe(inst["version"]), inst["id"]), reverse=True)
    return installed


def _build_install_destinations(nodes, installed_instances, top_version):
    eligible_nodes = [n for n in nodes if not n.get("nomodules")]
    labels = (top_version or {}).get("labels") or {}
    try:
        max_per_node = int(labels.get("org.nethserver.max-per-node", 9999))
    except Exception:
        max_per_node = 9999
    try:
        min_core = semver.Version.parse(str(labels.get("org.nethserver.min-core", "")))
    except Exception:
        min_core = semver.Version(0)

    destinations = []
    for node in eligible_nodes:
        nid = str(node["node_id"])
        count = sum(1 for inst in installed_instances if inst["node"] == nid)
        eligible = True
        reject_reason = None
        if count >= max_per_node:
            eligible = False
            reject_reason = {"message": "max_per_node_limit", "parameter": str(max_per_node)}
        else:
            node_ver = parse_version_safe(node["core_version"], semver.Version(999))
            if node_ver < min_core:
                eligible = False
                reject_reason = {"message": "min_core_requirement", "parameter": str(min_core)}
        destinations.append(
            {
                "node_id": node["node_id"],
                "ui_name": node["ui_name"],
                "core_version": node["core_version"],
                "instances": count,
                "eligible": eligible,
                "reject_reason": reject_reason,
            }
        )
    return destinations


def build_overview(rdb, include_catalog=True, force_refresh=False, module_id=None):
    """Build BetterRepo's unified cluster overview: repos, available apps, installed apps, and optional catalog."""
    cfg = state.get_config(rdb, module_id=module_id)
    hsubscription = rdb.hgetall("cluster/subscription") or {}
    has_sub = hsubscription.get("provider") in ("nscom", "nsent")
    node_core_versions = get_node_core_versions(rdb)
    leader_core_version = get_leader_core_version(rdb, node_core_versions=node_core_versions)
    nodes = list_nodes(rdb, node_core_versions=node_core_versions)
    repos = list_configured_repositories(rdb, module_id=module_id)
    enabled_repos = [r for r in repos if r["status"]]

    repo_modules = {}
    repo_errors = {}
    if enabled_repos:
        max_workers = min(8, len(enabled_repos))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(
                    _fetch_repository_modules,
                    rdb,
                    r["name"],
                    r["url"],
                    force_refresh,
                    module_id,
                    hsubscription,
                ): r["name"]
                for r in enabled_repos
            }
            for fut in as_completed(futures):
                rname = futures[fut]
                mods, err = fut.result()
                repo_modules[rname] = mods
                repo_errors[rname] = err

    cve_meta, cve_index = cvescan.build_cve_context(
        rdb,
        cfg,
        force_refresh=force_refresh,
        module_id=module_id,
    )
    forge_cve_url_map = cvescan.build_forge_url_map(cve_index) if cve_index else {}

    repo_by_name = {r["name"]: r for r in repos}
    for r in repos:
        if r["status"]:
            r["app_count"] = len(repo_modules.get(r["name"], []))
            r["fetch_error"] = repo_errors.get(r["name"], "")
        r["cve"] = cvescan.lookup_forge_cve(
            cve_index,
            repo_url=r["url"],
            url_map=forge_cve_url_map,
        )

    # Merge repository packages in strict (priority, name) descending order while
    # preserving every repository's own package record losslessly.
    primary_by_source = {}
    by_repo_raw = {}
    for r in enabled_repos:
        rname = r["name"]
        for pkg in repo_modules.get(rname, []):
            src = pkg["source"]
            by_repo_raw.setdefault(src, {})[rname] = pkg
            if src not in primary_by_source:
                primary_by_source[src] = copy.deepcopy(pkg)

    installed_by_source = list_installed_instances(rdb, skip_core_modules=True)
    auto_updates = rdb.hgetall("cluster/module_automatic_update") or {}
    pinned_repos, version_tracks = state.get_instance_policies(rdb, module_id=module_id)

    available_modules = []
    evaluated_offers_by_source = {}
    for source, primary_pkg in primary_by_source.items():
        offers = []
        any_core = False
        any_account_provider = False
        for rname, rpkg in by_repo_raw.get(source, {}).items():
            offer, is_core, is_ap = _evaluate_repo_offer(
                rpkg,
                repo_by_name[rname],
                leader_core_version,
                has_sub,
            )
            if is_core:
                any_core = True
            if is_ap:
                any_account_provider = True
            offers.append(offer)

        evaluated_offers_by_source[source] = offers
        if any_core:
            continue

        primary_offer = offers[0]
        inst_list = installed_by_source.get(source, [])
        top_ver = (
            primary_offer["versions"][0]
            if primary_offer["versions"]
            else (primary_offer["all_versions"][0] if primary_offer["all_versions"] else None)
        )
        mod_cve = cvescan.lookup_app_cve(
            cve_index,
            source=source,
            module_id=primary_pkg["id"],
        )
        ver_cve_map = cvescan.lookup_version_cve_map(cve_index, source)
        if ver_cve_map:
            for offer in offers:
                for vlist_key in ("versions", "all_versions"):
                    for vitem in offer.get(vlist_key) or []:
                        vc = ver_cve_map.get(str(vitem.get("tag") or ""))
                        if vc:
                            vitem["cve"] = {
                                "status": vc["status"],
                                "max_severity": vc["max_severity"],
                                "risk_level": vc["risk_level"],
                                "counts": vc["counts"],
                            }

        mod_entry = {
            "id": primary_pkg["id"],
            "name": primary_pkg.get("name") or primary_pkg["id"],
            "source": source,
            "description": primary_pkg.get("description") or {},
            "categories": primary_pkg.get("categories") or [],
            "authors": primary_pkg.get("authors") or [],
            "docs": primary_pkg.get("docs") or {},
            "logo": primary_pkg.get("logo") or "",
            "screenshots": primary_pkg.get("screenshots") or [],
            "repository": primary_offer["name"],
            "priority": primary_offer["priority"],
            "certification_level": primary_offer["certification_level"],
            "rootfull": primary_offer["rootfull"],
            "subscription_rootfull_warning": primary_offer["subscription_rootfull_warning"],
            "account_provider": any_account_provider,
            "versions": primary_offer["versions"],
            "all_versions": primary_offer["all_versions"],
            "repositories": offers,
            "installed": inst_list,
            "install_destinations": _build_install_destinations(nodes, inst_list, top_ver),
            "cve": mod_cve,
        }
        if "no_version_reason" in primary_offer:
            mod_entry["no_version_reason"] = primary_offer["no_version_reason"]
        available_modules.append(mod_entry)

    available_modules.sort(key=lambda m: (str(m["name"]).lower(), m["source"].lower()))
    available_by_source = {m["source"]: m for m in available_modules}

    # Evaluate every installed non-core instance (including custom/local-only instances)
    installed_apps = []
    for source, instances in installed_by_source.items():
        mod_meta = available_by_source.get(source)
        raw_offers = by_repo_raw.get(source, {})
        eval_offers = evaluated_offers_by_source.get(source, [])
        eval_offer_map = {o["name"]: o for o in eval_offers}
        primary_repo = next(iter(raw_offers.keys()), None)

        for inst in instances:
            iid = inst["id"]
            pinned_repo = (pinned_repos.get(iid) or "").strip()
            vtrack = (version_tracks.get(iid) or "").strip()
            effective_repo, repo_missing = resolve_effective_repo(
                pinned_repo,
                set(raw_offers.keys()),
                primary_repo,
                has_sub,
            )

            try:
                cur_ver = semver.Version.parse(inst["version"])
            except Exception:
                cur_ver = None
            cur_core = node_core_versions.get(inst["node"], leader_core_version)

            update_str = ""
            testing_update_str = ""
            available_versions = []
            # Compute per-repository upgrade summaries once and reuse effective_repo results
            instance_offers = []
            for rname, rpkg in raw_offers.items():
                rinfo = repo_by_name[rname]
                eo = eval_offer_map[rname]
                offer_upd = None
                offer_tupd = None
                offer_avail = []
                if cur_ver is not None:
                    offer_upd, offer_tupd, offer_avail = compute_instance_update_candidates(
                        rpkg.get("versions", []),
                        cur_ver,
                        cur_core,
                        vtrack,
                        rinfo["testing"],
                        eo["certification_level"],
                        has_sub,
                    )
                if effective_repo and not repo_missing and rname == effective_repo:
                    update_str = str(offer_upd) if offer_upd else ""
                    testing_update_str = str(offer_tupd) if offer_tupd else ""
                    available_versions = offer_avail
                instance_offers.append(
                    {
                        "name": rname,
                        "priority": rinfo["priority"],
                        "testing": bool(rinfo["testing"]),
                        "tier": rinfo["tier"],
                        "certification_level": eo["certification_level"],
                        "rootfull": eo["rootfull"],
                        "subscription_rootfull_warning": eo["subscription_rootfull_warning"],
                        "latest_version": eo["versions"][0]["tag"] if eo["versions"] else "",
                        "available_versions": offer_avail,
                    }
                )

            inst_is_rootfull = ("rootfull" in inst["flags"]) or (
                bool(mod_meta["rootfull"]) if mod_meta else False
            )
            inst_cve = cvescan.lookup_app_cve(
                cve_index,
                source=source,
                module_id=inst["module"],
                installed_version=inst["version"],
            )
            inst_ver_cve_map = cvescan.lookup_version_cve_map(cve_index, source)
            if inst_ver_cve_map:
                for av in available_versions:
                    vc = inst_ver_cve_map.get(str(av.get("tag") or ""))
                    if vc:
                        av["cve"] = {
                            "status": vc["status"],
                            "max_severity": vc["max_severity"],
                            "risk_level": vc["risk_level"],
                            "counts": vc["counts"],
                        }
                for ioffer in instance_offers:
                    for av in ioffer.get("available_versions") or []:
                        if "cve" in av:
                            continue
                        vc = inst_ver_cve_map.get(str(av.get("tag") or ""))
                        if vc:
                            av["cve"] = {
                                "status": vc["status"],
                                "max_severity": vc["max_severity"],
                                "risk_level": vc["risk_level"],
                                "counts": vc["counts"],
                            }

            installed_apps.append(
                {
                    "id": iid,
                    "source": source,
                    "module": inst["module"],
                    "name": (mod_meta["name"] if mod_meta else inst["module"].capitalize()),
                    "logo": (mod_meta["logo"] if mod_meta else ""),
                    "description": (mod_meta["description"] if mod_meta else {}),
                    "ui_name": inst["ui_name"],
                    "ui_note": inst["ui_note"],
                    "node": inst["node"],
                    "node_ui_name": inst["node_ui_name"],
                    "version": inst["version"],
                    "digest": inst["digest"],
                    "flags": inst["flags"],
                    "automatic_updates": auto_updates.get(iid, "1") == "1",
                    "rootfull": inst_is_rootfull,
                    "repository": pinned_repo or None,
                    "effective_repository": effective_repo,
                    "repository_missing": repo_missing,
                    "version_track": vtrack,
                    "update": update_str,
                    "testing_update": testing_update_str,
                    "available_versions": available_versions,
                    "offers": instance_offers,
                    "cve": inst_cve,
                }
            )

    installed_apps.sort(key=lambda item: (item["name"].lower(), item["id"].lower()))

    overview = {
        "config": cfg,
        "subscription_is_active": has_sub,
        "leader_core_version": str(leader_core_version),
        "nodes": nodes,
        "repositories": repos,
        "available_modules": available_modules,
        "installed_apps": installed_apps,
        "cve": cve_meta,
    }
    if include_catalog:
        repo_screenshots_by_source = {}
        for src, offers_by_repo in by_repo_raw.items():
            best_shots = []
            for rpkg in offers_by_repo.values():
                rshots = rpkg.get("screenshots") or []
                if len(rshots) > len(best_shots):
                    best_shots = rshots
            if best_shots:
                repo_screenshots_by_source[src] = best_shots
        overview["catalog"] = catalog.build_catalog_view(
            rdb,
            cfg,
            repos,
            installed_by_source,
            leader_core_version,
            has_sub,
            force_refresh=force_refresh,
            module_id=module_id,
            cve_index=cve_index,
            repo_screenshots_by_source=repo_screenshots_by_source,
        )
    return overview
