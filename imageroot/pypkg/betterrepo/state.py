#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

import json
import os
import re
import sys
import tempfile
import urllib.parse

import agent
import semver

DEFAULT_CATALOG_URL = "https://nethserver.github.io/ns8-apps/catalog.json"
DEFAULT_CVE_URL = "https://bls-isp.github.io/ns8-cveScan/cve-report.json"

DEFAULT_PRIORITY_OFFICIAL = 100
DEFAULT_PRIORITY_NETHFORGE = 80
DEFAULT_PRIORITY_COMMUNITY = 50
MIN_REPOSITORY_PRIORITY = 0
MAX_REPOSITORY_PRIORITY = 1000

RESERVED_REPO_NAMES = {"default", "subscription", "nethforge"}
STATE_FILE_NAME = "betterrepo-state.json"
STATE_SCHEMA_VERSION = 1

_MAJOR_TRACK_RE = re.compile(r"^(?:0|[1-9][0-9]*)\.x$", re.ASCII)
_MINOR_TRACK_RE = re.compile(r"^(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.x$", re.ASCII)
_INSTANCE_ID_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9_-]*[0-9]+$", re.ASCII)


def get_module_id():
    return os.environ.get("MODULE_ID", "betterrepo1")


def key_config(module_id=None):
    return f"module/{module_id or get_module_id()}/config"


def key_repo_priority(module_id=None):
    return f"module/{module_id or get_module_id()}/repo_priority"


def key_instance_repository(module_id=None):
    return f"module/{module_id or get_module_id()}/instance_repository"


def key_instance_version_track(module_id=None):
    return f"module/{module_id or get_module_id()}/instance_version_track"


def key_catalog_cache(module_id=None):
    return f"module/{module_id or get_module_id()}/catalog_cache"


def key_cve_cache(module_id=None):
    return f"module/{module_id or get_module_id()}/cve_cache"


def key_repodata_cache(repo_name, module_id=None):
    return f"module/{module_id or get_module_id()}/repodata_cache/{repo_name}"


def key_repodata_cache_pattern(module_id=None):
    return f"module/{module_id or get_module_id()}/repodata_cache/*"


def normalize_repo_url(url):
    """Normalize a repository base URL with a single trailing slash."""
    if not url or not isinstance(url, str):
        return ""
    stripped = url.strip()
    if not stripped:
        return ""
    return stripped.rstrip("/") + "/"


def is_valid_catalog_url(url):
    """Validate that a catalog or forge URL is a well-formed HTTPS URI."""
    if not url or not isinstance(url, str):
        return False
    if any(ch.isspace() for ch in url):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        _ = parsed.port
    except Exception:
        return False
    return parsed.scheme == "https" and bool(parsed.netloc) and bool(parsed.hostname)


def is_valid_repo_url(url):
    """Validate that a cluster repository URL is a well-formed HTTP(S) URI."""
    if not url or not isinstance(url, str):
        return False
    if any(ch.isspace() for ch in url):
        return False
    try:
        parsed = urllib.parse.urlparse(url)
        _ = parsed.port
    except Exception:
        return False
    return parsed.scheme in ("https", "http") and bool(parsed.netloc) and bool(parsed.hostname)


def is_valid_instance_id(instance_id):
    return isinstance(instance_id, str) and bool(_INSTANCE_ID_RE.match(instance_id))


def default_repository_priority(repo_name, repo_url=""):
    """Return the default numeric priority for a repository (higher wins).

    Official/NethForge tiers are matched by authority hostname (or the built-in
    'default' repository name for official mirrors) so untrusted community URLs
    cannot escalate priority via reserved names.
    """
    if repo_name == "__local__":
        return 0
    if repo_url:
        try:
            hostname = (urllib.parse.urlparse(repo_url).hostname or "").lower()
        except Exception:
            hostname = ""
        if hostname in ("distfeed.nethserver.org", "subscription.nethserver.com") or repo_name == "default":
            return DEFAULT_PRIORITY_OFFICIAL
        if hostname == "forge.nethserver.org":
            return DEFAULT_PRIORITY_NETHFORGE
        return DEFAULT_PRIORITY_COMMUNITY
    if repo_name in ("default", "subscription"):
        return DEFAULT_PRIORITY_OFFICIAL
    if repo_name == "nethforge":
        return DEFAULT_PRIORITY_NETHFORGE
    return DEFAULT_PRIORITY_COMMUNITY


def classify_repository_tier(repo_name, repo_url=""):
    prio = default_repository_priority(repo_name, repo_url)
    if prio >= DEFAULT_PRIORITY_OFFICIAL:
        return "official"
    if prio >= DEFAULT_PRIORITY_NETHFORGE:
        return "nethforge"
    return "community"


def clamp_priority(value):
    return max(MIN_REPOSITORY_PRIORITY, min(MAX_REPOSITORY_PRIORITY, int(value)))


def get_effective_repo_priority(repo_name, repo_hash, priority_overrides=None):
    """Resolve effective numeric priority (module override > repo hash > default tier)."""
    overrides = priority_overrides or {}
    raw_override = overrides.get(repo_name)
    if raw_override is not None and str(raw_override).strip() != "":
        try:
            return clamp_priority(str(raw_override).strip()), True
        except (ValueError, TypeError):
            pass
    raw_repo = (repo_hash or {}).get("priority")
    if raw_repo is not None and str(raw_repo).strip() != "":
        try:
            return clamp_priority(str(raw_repo).strip()), False
        except (ValueError, TypeError):
            pass
    return default_repository_priority(repo_name, (repo_hash or {}).get("url", "")), False


def is_valid_version_track(track):
    """Validate a per-instance version track string.

    Accepted values:
    - "" (empty): follow latest compatible release
    - "<major>.x": stay on the given major release line
    - "<major>.<minor>.x": stay on the given major.minor release line
    - "=<semver>": pin to an exact semantic version
    """
    if not isinstance(track, str):
        return False
    value = track.strip()
    if value == "":
        return True
    if _MAJOR_TRACK_RE.match(value) or _MINOR_TRACK_RE.match(value):
        return True
    if value.startswith("=") and len(value) > 1:
        try:
            semver.Version.parse(value[1:])
            return True
        except Exception:
            return False
    return False


def version_matches_track(version_obj, track):
    """Return True if a parsed semver.Version satisfies the configured track."""
    if not track:
        return True
    value = str(track).strip()
    if not value:
        return True
    if value.startswith("="):
        try:
            pinned = semver.Version.parse(value[1:])
        except Exception:
            return False
        return version_obj == pinned
    if _MAJOR_TRACK_RE.match(value):
        return version_obj.major == int(value[:-2])
    if _MINOR_TRACK_RE.match(value):
        major_str, minor_str = value[:-2].split(".", 1)
        return version_obj.major == int(major_str) and version_obj.minor == int(minor_str)
    print(agent.SD_WARNING + f"Ignoring unknown version_track '{value}'", file=sys.stderr)
    return False


def get_config(rdb, module_id=None):
    """Read BetterRepo module configuration from module/<id>/config."""
    raw = rdb.hgetall(key_config(module_id)) or {}
    catalog_enabled = raw.get("catalog_enabled", "1") != "0"
    catalog_url = (raw.get("catalog_url") or "").strip() or DEFAULT_CATALOG_URL
    cve_enabled = raw.get("cve_enabled", "1") != "0"
    cve_url = (raw.get("cve_url") or "").strip() or DEFAULT_CVE_URL
    show_testing_by_default = raw.get("show_testing_by_default", "0") == "1"
    auto_pin_on_install = raw.get("auto_pin_on_install", "1") != "0"
    return {
        "catalog_enabled": catalog_enabled,
        "catalog_url": catalog_url,
        "default_catalog_url": DEFAULT_CATALOG_URL,
        "cve_enabled": cve_enabled,
        "cve_url": cve_url,
        "default_cve_url": DEFAULT_CVE_URL,
        "show_testing_by_default": show_testing_by_default,
        "auto_pin_on_install": auto_pin_on_install,
    }


def set_config(
    rdb,
    catalog_enabled=None,
    catalog_url=None,
    cve_enabled=None,
    cve_url=None,
    show_testing_by_default=None,
    auto_pin_on_install=None,
    module_id=None,
    persist=True,
):
    """Persist BetterRepo configuration in Redis and invalidate caches on URL/toggle change."""
    current = get_config(rdb, module_id=module_id)
    new_enabled = current["catalog_enabled"] if catalog_enabled is None else bool(catalog_enabled)
    if catalog_url is None:
        new_url = current["catalog_url"]
    else:
        stripped = str(catalog_url).strip()
        new_url = stripped or DEFAULT_CATALOG_URL
    if not is_valid_catalog_url(new_url):
        raise ValueError("invalid_catalog_url")

    new_cve_enabled = current["cve_enabled"] if cve_enabled is None else bool(cve_enabled)
    if cve_url is None:
        new_cve_url = current["cve_url"]
    else:
        stripped_cve = str(cve_url).strip()
        new_cve_url = stripped_cve or DEFAULT_CVE_URL
    if not is_valid_catalog_url(new_cve_url):
        raise ValueError("invalid_cve_url")

    new_testing = (
        current["show_testing_by_default"]
        if show_testing_by_default is None
        else bool(show_testing_by_default)
    )
    new_auto_pin = (
        current["auto_pin_on_install"]
        if auto_pin_on_install is None
        else bool(auto_pin_on_install)
    )

    rdb.hset(
        key_config(module_id),
        mapping={
            "catalog_enabled": "1" if new_enabled else "0",
            "catalog_url": new_url,
            "cve_enabled": "1" if new_cve_enabled else "0",
            "cve_url": new_cve_url,
            "show_testing_by_default": "1" if new_testing else "0",
            "auto_pin_on_install": "1" if new_auto_pin else "0",
        },
    )
    if new_url != current["catalog_url"] or new_enabled != current["catalog_enabled"]:
        rdb.delete(key_catalog_cache(module_id))
    if new_cve_url != current["cve_url"] or new_cve_enabled != current["cve_enabled"]:
        rdb.delete(key_cve_cache(module_id))

    if persist:
        persist_state_file(rdb, module_id=module_id)

    return get_config(rdb, module_id=module_id)


def get_repo_priorities(rdb, module_id=None):
    return rdb.hgetall(key_repo_priority(module_id)) or {}


def set_repo_priority(rdb, repo_name, priority, module_id=None, persist=True):
    """Set or reset (when priority is None) a repository's numeric priority override."""
    k = key_repo_priority(module_id)
    if priority is None:
        rdb.hdel(k, repo_name)
    else:
        prio = clamp_priority(priority)
        rdb.hset(k, repo_name, str(prio))
    if persist:
        persist_state_file(rdb, module_id=module_id)


def get_instance_policies(rdb, module_id=None):
    repos = rdb.hgetall(key_instance_repository(module_id)) or {}
    tracks = rdb.hgetall(key_instance_version_track(module_id)) or {}
    return repos, tracks


def set_instance_policy(rdb, instance_id, repository=None, version_track=None, module_id=None, persist=True):
    """Set or clear per-instance repository pin and version track."""
    k_repo = key_instance_repository(module_id)
    k_track = key_instance_version_track(module_id)

    if repository is not None:
        clean_repo = str(repository).strip()
        if clean_repo:
            rdb.hset(k_repo, instance_id, clean_repo)
        else:
            rdb.hdel(k_repo, instance_id)

    if version_track is not None:
        clean_track = str(version_track).strip()
        if clean_track:
            if not is_valid_version_track(clean_track):
                raise ValueError("invalid_version_track")
            rdb.hset(k_track, instance_id, clean_track)
        else:
            rdb.hdel(k_track, instance_id)

    if persist:
        persist_state_file(rdb, module_id=module_id)

    return {
        "instance": instance_id,
        "repository": (rdb.hget(k_repo, instance_id) or "").strip(),
        "version_track": (rdb.hget(k_track, instance_id) or "").strip(),
    }


def clear_caches(rdb, module_id=None):
    """Delete BetterRepo catalog, CVE, and repodata cache keys in module/<id>/*."""
    deleted = 0
    if rdb.delete(key_catalog_cache(module_id)):
        deleted += 1
    if rdb.delete(key_cve_cache(module_id)):
        deleted += 1
    for cache_key in list(rdb.scan_iter(key_repodata_cache_pattern(module_id))):
        if rdb.delete(cache_key):
            deleted += 1
    return deleted


def _state_file_path():
    state_dir = os.environ.get("AGENT_STATE_DIR") or os.getcwd()
    return os.path.join(state_dir, STATE_FILE_NAME)


def export_state_dict(rdb, module_id=None):
    cfg = get_config(rdb, module_id=module_id)
    priorities = get_repo_priorities(rdb, module_id=module_id)
    inst_repos, inst_tracks = get_instance_policies(rdb, module_id=module_id)
    return {
        "schema_version": STATE_SCHEMA_VERSION,
        "config": {
            "catalog_enabled": cfg["catalog_enabled"],
            "catalog_url": cfg["catalog_url"],
            "cve_enabled": cfg["cve_enabled"],
            "cve_url": cfg["cve_url"],
            "show_testing_by_default": cfg["show_testing_by_default"],
            "auto_pin_on_install": cfg["auto_pin_on_install"],
        },
        "repo_priority": dict(sorted(priorities.items())),
        "instance_repository": dict(sorted(inst_repos.items())),
        "instance_version_track": dict(sorted(inst_tracks.items())),
    }


def persist_state_file(rdb, module_id=None, target_path=None):
    """Atomically write BetterRepo state snapshot for Restic backup and clone-module."""
    path = target_path or _state_file_path()
    parent = os.path.dirname(path) or "."
    if not os.path.isdir(parent):
        return False
    payload = export_state_dict(rdb, module_id=module_id)
    tmp_path = None
    try:
        fd, tmp_path = tempfile.mkstemp(prefix=".betterrepo-state-", suffix=".tmp", dir=parent)
        with os.fdopen(fd, "w", encoding="utf-8") as fp:
            json.dump(payload, fp, indent=2, sort_keys=True)
            fp.write("\n")
        os.replace(tmp_path, path)
        return True
    except Exception as ex:
        print(agent.SD_WARNING + f"Unable to persist {path}: {ex}", file=sys.stderr)
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
        return False


def restore_state_file(rdb, module_id=None, source_path=None):
    """Restore BetterRepo Redis keys from a backed-up or cloned state JSON file."""
    path = source_path or _state_file_path()
    if not os.path.isfile(path):
        return False
    with open(path, "r", encoding="utf-8") as fp:
        payload = json.load(fp)
    if not isinstance(payload, dict):
        return False

    cfg = payload.get("config") or {}
    if isinstance(cfg, dict):
        url = cfg.get("catalog_url")
        if url and not is_valid_catalog_url(url):
            url = DEFAULT_CATALOG_URL
        cve_url = cfg.get("cve_url")
        if cve_url and not is_valid_catalog_url(cve_url):
            cve_url = DEFAULT_CVE_URL
        set_config(
            rdb,
            catalog_enabled=bool(cfg.get("catalog_enabled", True)),
            catalog_url=url or DEFAULT_CATALOG_URL,
            cve_enabled=bool(cfg.get("cve_enabled", True)),
            cve_url=cve_url or DEFAULT_CVE_URL,
            show_testing_by_default=bool(cfg.get("show_testing_by_default", False)),
            auto_pin_on_install=bool(cfg.get("auto_pin_on_install", True)),
            module_id=module_id,
            persist=False,
        )

    k_prio = key_repo_priority(module_id)
    rdb.delete(k_prio)
    raw_prios = payload.get("repo_priority") or {}
    if isinstance(raw_prios, dict):
        for rname, rval in raw_prios.items():
            if not isinstance(rname, str) or not rname.strip():
                continue
            try:
                rdb.hset(k_prio, rname.strip(), str(clamp_priority(rval)))
            except (ValueError, TypeError):
                continue

    k_inst_repo = key_instance_repository(module_id)
    rdb.delete(k_inst_repo)
    raw_inst_repos = payload.get("instance_repository") or {}
    if isinstance(raw_inst_repos, dict):
        for iid, rname in raw_inst_repos.items():
            if is_valid_instance_id(iid) and isinstance(rname, str) and rname.strip():
                rdb.hset(k_inst_repo, iid, rname.strip())

    k_inst_track = key_instance_version_track(module_id)
    rdb.delete(k_inst_track)
    raw_inst_tracks = payload.get("instance_version_track") or {}
    if isinstance(raw_inst_tracks, dict):
        for iid, track in raw_inst_tracks.items():
            if is_valid_instance_id(iid) and isinstance(track, str) and track.strip() and is_valid_version_track(track):
                rdb.hset(k_inst_track, iid, track.strip())

    clear_caches(rdb, module_id=module_id)
    persist_state_file(rdb, module_id=module_id, target_path=path)
    return True
