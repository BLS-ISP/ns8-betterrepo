#
# Copyright (C) 2026 GeneraBlack
# SPDX-License-Identifier: GPL-3.0-or-later
#

import fnmatch
import io
import json
import os
import pathlib
import py_compile
import re
import runpy
import sys
import types
from unittest import mock

import jsonschema
import pytest
import semver

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]
PYPKG_DIR = REPO_ROOT / "imageroot" / "pypkg"
ACTIONS_DIR = REPO_ROOT / "imageroot" / "actions"
BIN_DIR = REPO_ROOT / "imageroot" / "bin"
UI_DIR = REPO_ROOT / "ui"

if str(PYPKG_DIR) not in sys.path:
    sys.path.insert(0, str(PYPKG_DIR))


class FakeRedis:
    """In-memory subset of redis.Redis matching NS8 module ACL operations."""

    def __init__(self):
        self._strings = {}
        self._hashes = {}
        self._sets = {}
        self._ttls = {}

    def _all_keys(self):
        return set(self._strings) | set(self._hashes) | set(self._sets)

    def exists(self, key):
        return 1 if key in self._all_keys() else 0

    def delete(self, *keys):
        removed = 0
        for key in keys:
            found = False
            for store in (self._strings, self._hashes, self._sets):
                if key in store:
                    del store[key]
                    found = True
            self._ttls.pop(key, None)
            if found:
                removed += 1
        return removed

    def expire(self, key, ttl):
        self._ttls[key] = ttl
        return True

    def get(self, key):
        return self._strings.get(key)

    def set(self, key, value):
        self._strings[key] = str(value)
        return True

    def hget(self, key, field):
        return self._hashes.get(key, {}).get(field)

    def hgetall(self, key):
        return dict(self._hashes.get(key, {}))

    def hexists(self, key, field):
        return field in self._hashes.get(key, {})

    def hvals(self, key):
        return list(self._hashes.get(key, {}).values())

    def hset(self, key, field=None, value=None, mapping=None):
        bucket = self._hashes.setdefault(key, {})
        if mapping is not None:
            for k, v in mapping.items():
                bucket[str(k)] = str(v)
        elif field is not None:
            bucket[str(field)] = str(value)
        return 1

    def hdel(self, key, *fields):
        bucket = self._hashes.get(key)
        if not bucket:
            return 0
        removed = 0
        for f in fields:
            if f in bucket:
                del bucket[f]
                removed += 1
        if not bucket:
            self._hashes.pop(key, None)
        return removed

    def sadd(self, key, *members):
        s = self._sets.setdefault(key, set())
        for m in members:
            s.add(str(m))
        return len(members)

    def smembers(self, key):
        return set(self._sets.get(key, set()))

    def scan_iter(self, pattern="*"):
        for key in sorted(self._all_keys()):
            if fnmatch.fnmatchcase(key, pattern):
                yield key


def _install_fake_agent(rdb, env_store=None, status_log=None):
    fake_agent = types.ModuleType("agent")
    fake_agent.SD_INFO = "<6>"
    fake_agent.SD_WARNING = "<4>"
    fake_agent.SD_ERR = "<3>"
    fake_agent.SD_DEBUG = "<7>"
    env_store = env_store if env_store is not None else {}
    status_log = status_log if status_log is not None else []

    fake_agent.redis_connect = lambda privileged=False, use_replica=False, **kw: rdb
    fake_agent.set_env = lambda k, v: env_store.__setitem__(k, str(v))
    fake_agent.dump_env = lambda: None
    fake_agent.set_status = lambda st: status_log.append(st)
    fake_agent.read_envfile = lambda path: {"CORE_IMAGE": "ghcr.io/nethserver/core:3.6.0"}
    sys.modules["agent"] = fake_agent
    return fake_agent, env_store, status_log


# Install fake agent before importing betterrepo
_BOOT_RDB = FakeRedis()
_install_fake_agent(_BOOT_RDB)

from betterrepo import catalog, cvescan, resolver, state  # noqa: E402


class FakeResponse:
    def __init__(self, body, status_code=200, headers=None):
        self._body = body if isinstance(body, bytes) else body.encode("utf-8")
        self.status_code = status_code
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def iter_content(self, chunk_size=65536):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i : i + chunk_size]


def _make_sample_repodata_pkg(
    app_id,
    name,
    source,
    versions,
    rootfull=False,
    flags="",
):
    ver_list = []
    for item in versions:
        if isinstance(item, str):
            tag, labels = item, {}
        else:
            tag, labels = item["tag"], dict(item.get("labels") or {})
        labels.setdefault("org.nethserver.rootfull", "1" if rootfull else "0")
        if flags:
            labels.setdefault("org.nethserver.flags", flags)
        ver_list.append({"tag": tag, "testing": "-" in tag, "labels": labels})
    return {
        "id": app_id,
        "name": name,
        "source": source,
        "description": {"en": f"{name} app"},
        "categories": ["collaboration"],
        "authors": [{"name": "Tester", "email": "test@example.org"}],
        "docs": {
            "documentation_url": "https://example.org/docs",
            "code_url": f"https://github.com/example/{app_id}",
            "bug_url": f"https://github.com/example/{app_id}/issues",
        },
        "logo": "logo.png",
        "screenshots": ["shot1.png"],
        "versions": ver_list,
    }


def _seed_cluster(rdb, subscribed=False, core_ver="3.6.0"):
    rdb.hset("cluster/environment", "NODE_ID", "1")
    rdb.hset("node/1/environment", "IMAGE_URL", f"ghcr.io/nethserver/core:{core_ver}")
    rdb.set("node/1/ui_name", "leader-1")
    if subscribed:
        rdb.hset(
            "cluster/subscription",
            mapping={"provider": "nsent", "system_id": "sys1", "auth_token": "secret"},
        )


def test_url_and_track_validation():
    assert state.is_valid_catalog_url("https://nethserver.github.io/ns8-apps/catalog.json")
    assert not state.is_valid_catalog_url("http://nethserver.github.io/ns8-apps/catalog.json")
    assert not state.is_valid_catalog_url("https://example.org/bad url")
    assert not state.is_valid_catalog_url("https://example.org:99999/cat.json")
    assert not state.is_valid_catalog_url("")

    assert state.is_valid_version_track("")
    assert state.is_valid_version_track("1.x")
    assert state.is_valid_version_track("1.2.x")
    assert state.is_valid_version_track("=1.2.3")
    assert state.is_valid_version_track("=1.2.3-beta.1")
    assert not state.is_valid_version_track("1.2")
    assert not state.is_valid_version_track("01.x")
    assert not state.is_valid_version_track("=not-a-semver")
    assert not state.is_valid_version_track(123)

    v123 = semver.Version.parse("1.2.3")
    v130 = semver.Version.parse("1.3.0")
    v200 = semver.Version.parse("2.0.0")
    assert state.version_matches_track(v123, "")
    assert state.version_matches_track(v123, "1.x")
    assert not state.version_matches_track(v200, "1.x")
    assert state.version_matches_track(v123, "1.2.x")
    assert not state.version_matches_track(v130, "1.2.x")
    assert state.version_matches_track(v123, "=1.2.3")
    assert not state.version_matches_track(v130, "=1.2.3")


def test_default_priority_and_reserved_slugs():
    assert state.default_repository_priority("default", "https://distfeed.nethserver.org/ns8/updates/") == 100
    assert state.default_repository_priority("subscription", "https://subscription.nethserver.com/distfeed/") == 100
    assert state.default_repository_priority("nethforge", "https://forge.nethserver.org/ns8/updates/") == 80
    # Untrusted URL cannot escalate priority using reserved name 'nethforge' or 'subscription'
    assert state.default_repository_priority("nethforge", "https://evil.example.org/ns8/") == 50
    assert state.default_repository_priority("subscription", "https://evil.example.org/ns8/") == 50

    assert catalog.suggest_repo_name("default", []) == "community-default"
    assert catalog.suggest_repo_name("subscription", []) == "community-subscription"
    assert catalog.suggest_repo_name("nethforge", []) == "community-nethforge"
    assert catalog.suggest_repo_name("mrmarkuz", ["mrmarkuz"]) == "mrmarkuz-2"


def test_state_backup_and_restore_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")

    rdb1 = FakeRedis()
    state.set_config(
        rdb1,
        catalog_enabled=False,
        catalog_url="https://custom.example.org/catalog.json",
        cve_enabled=False,
        cve_url="https://custom.example.org/cve-report.json",
        show_testing_by_default=True,
        auto_pin_on_install=False,
    )
    state.set_repo_priority(rdb1, "mrmarkuz", 85)
    state.set_instance_policy(rdb1, "glpi1", repository="mrmarkuz", version_track="1.2.x")

    state_file = tmp_path / state.STATE_FILE_NAME
    assert state_file.is_file()

    # Restore into a fresh Redis instance under a new cloned module ID
    rdb2 = FakeRedis()
    monkeypatch.setenv("MODULE_ID", "betterrepo2")
    assert state.restore_state_file(rdb2) is True

    cfg2 = state.get_config(rdb2)
    assert cfg2["catalog_enabled"] is False
    assert cfg2["catalog_url"] == "https://custom.example.org/catalog.json"
    assert cfg2["cve_enabled"] is False
    assert cfg2["cve_url"] == "https://custom.example.org/cve-report.json"
    assert cfg2["show_testing_by_default"] is True
    assert cfg2["auto_pin_on_install"] is False
    assert state.get_repo_priorities(rdb2) == {"mrmarkuz": "85"}
    inst_repos, inst_tracks = state.get_instance_policies(rdb2)
    assert inst_repos == {"glpi1": "mrmarkuz"}
    assert inst_tracks == {"glpi1": "1.2.x"}


def test_catalog_bounded_redirects_size_cap_and_disabled_mode(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb)

    # Disabled catalog must make zero HTTP requests
    cfg = state.set_config(rdb, catalog_enabled=False)
    with mock.patch.object(catalog, "get_http_session", side_effect=AssertionError("Should not fetch")):
        view = catalog.build_catalog_view(rdb, cfg, [], {}, semver.Version.parse("3.6.0"), False)
    assert view["enabled"] is False
    assert view["apps"] == []

    # Reject HTTP downgrade redirect
    class DowngradeSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            return FakeResponse(b"", status_code=302, headers={"Location": "http://insecure.example.org/cat.json"})

    with pytest.raises(ValueError, match="invalid_redirect_url"):
        catalog.http_get_bounded(DowngradeSession(), "https://secure.example.org/cat.json")

    # Reject oversized payload
    class HugeSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            return FakeResponse(b"x" * 2048, status_code=200)

    with pytest.raises(ValueError, match="payload_too_large"):
        catalog.http_get_bounded(HugeSession(), "https://secure.example.org/cat.json", max_bytes=1024)


def test_cross_origin_redirect_strips_auth_credentials():
    seen = []

    class RedirectSession:
        def __init__(self):
            self.auth = ("sys1", "secret-hash")
            self.headers = {"User-Agent": "ns8-downloader", "Authorization": "Basic leak"}

        def get(self, url, **kw):
            seen.append((url, self.auth, dict(self.headers)))
            if "subscription.nethserver.com" in url:
                return FakeResponse(
                    b"",
                    status_code=302,
                    headers={"Location": "https://cdn.other-host.example/repodata.json"},
                )
            return FakeResponse(b"[]", status_code=200)

    sess = RedirectSession()
    raw, _ = catalog.http_get_bounded(sess, "https://subscription.nethserver.com/distfeed/repodata.json")
    assert raw == "[]"
    assert len(seen) == 2
    assert seen[0][1] == ("sys1", "secret-hash")
    assert seen[1][1] is None
    assert "Authorization" not in seen[1][2]


def test_orphaned_installed_rootfull_flag_preserved(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb, subscribed=True, core_ver="3.6.0")
    state.set_config(rdb, catalog_enabled=False, cve_enabled=False)

    # Installed rootfull instance whose source is not present in any enabled repository
    rdb.hset("cluster/module_node", "customrf1", "1")
    rdb.hset(
        "module/customrf1/environment",
        mapping={"IMAGE_URL": "ghcr.io/local/customrf:1.0.0", "IMAGE_DIGEST": "sha256:99"},
    )
    rdb.sadd("module/customrf1/flags", "rootfull")

    overview = resolver.build_overview(rdb, include_catalog=False, force_refresh=False)
    assert len(overview["installed_apps"]) == 1
    assert overview["installed_apps"][0]["id"] == "customrf1"
    assert overview["installed_apps"][0]["rootfull"] is True


def test_lossless_multi_repo_priority_rootfull_freedom_and_instance_pinning(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    # Active enterprise subscription! BetterRepo must warn on rootfull, NEVER block.
    _seed_cluster(rdb, subscribed=True, core_ver="3.6.0")

    # Worker node 2 with older core 3.2.0
    rdb.hset("node/2/environment", "IMAGE_URL", "ghcr.io/nethserver/core:3.2.0")
    rdb.set("node/2/ui_name", "worker-2")

    # Two community repos offering the SAME image source (testing Z->A defeat!)
    # 'z_repo' has default priority 50; 'a_repo' gets custom priority 90 -> 'a_repo' MUST win!
    rdb.hset("cluster/repository/subscription", mapping={"url": "https://subscription.nethserver.com/distfeed/", "status": "1", "testing": "0"})
    rdb.hset("cluster/repository/z_repo", mapping={"url": "https://z.example.org/ns8/", "status": "1", "testing": "0"})
    rdb.hset("cluster/repository/a_repo", mapping={"url": "https://a.example.org/ns8/", "status": "1", "testing": "0"})
    state.set_repo_priority(rdb, "a_repo", 90)
    state.set_config(rdb, catalog_enabled=False, cve_enabled=False)

    # Installed instances:
    # 1) glpi1 on node 1 at 1.1.0, pinned to z_repo on track 1.x
    # 2) glpi2 on node 2 (core 3.2.0) at 1.1.0, unpinned (follows highest priority a_repo)
    # 3) mail1 on node 1 at 1.0.0, pinned to 'default' -> must seamlessly transition to 'subscription'
    # 4) orphan1 on node 1 at 1.0.0, pinned to removed repo 'gone_repo' -> repository_missing=True
    rdb.hset("cluster/module_node", mapping={"glpi1": "1", "glpi2": "2", "mail1": "1", "orphan1": "1", "traefik1": "1"})
    rdb.hset("module/glpi1/environment", mapping={"IMAGE_URL": "ghcr.io/community/glpi:1.1.0", "IMAGE_DIGEST": "sha256:1"})
    rdb.hset("module/glpi2/environment", mapping={"IMAGE_URL": "ghcr.io/community/glpi:1.1.0", "IMAGE_DIGEST": "sha256:2"})
    rdb.hset("module/mail1/environment", mapping={"IMAGE_URL": "ghcr.io/nethserver/mail:1.0.0", "IMAGE_DIGEST": "sha256:3"})
    rdb.hset("module/orphan1/environment", mapping={"IMAGE_URL": "ghcr.io/community/glpi:1.0.0", "IMAGE_DIGEST": "sha256:4"})
    rdb.hset("module/traefik1/environment", mapping={"IMAGE_URL": "ghcr.io/nethserver/traefik:3.0.0", "IMAGE_DIGEST": "sha256:5"})
    rdb.sadd("module/traefik1/flags", "core_module")

    state.set_instance_policy(rdb, "glpi1", repository="z_repo", version_track="1.x")
    state.set_instance_policy(rdb, "mail1", repository="default", version_track="")
    state.set_instance_policy(rdb, "orphan1", repository="gone_repo", version_track="")

    repodata_by_host = {
        "subscription.nethserver.com": [
            _make_sample_repodata_pkg("mail", "Mail", "ghcr.io/nethserver/mail", ["1.1.0", "1.0.0"]),
            _make_sample_repodata_pkg("traefik", "Traefik", "ghcr.io/nethserver/traefik", ["3.1.0"], flags="core_module"),
        ],
        "a.example.org": [
            _make_sample_repodata_pkg(
                "glpi",
                "GLPI",
                "ghcr.io/community/glpi",
                [
                    {"tag": "2.0.0", "labels": {"org.nethserver.min-core": "3.5.0", "org.nethserver.rootfull": "1"}},
                    {"tag": "1.2.0", "labels": {"org.nethserver.min-core": "3.0.0", "org.nethserver.min-from": "1.1.0", "org.nethserver.rootfull": "1"}},
                    {"tag": "1.1.0", "labels": {"org.nethserver.min-core": "3.0.0", "org.nethserver.rootfull": "1"}},
                ],
                rootfull=True,
            ),
        ],
        "z.example.org": [
            _make_sample_repodata_pkg(
                "glpi",
                "GLPI",
                "ghcr.io/community/glpi",
                [
                    {"tag": "2.1.0", "labels": {"org.nethserver.min-core": "3.0.0", "org.nethserver.rootfull": "1"}},
                    {"tag": "1.3.0", "labels": {"org.nethserver.min-core": "3.0.0", "org.nethserver.rootfull": "1"}},
                    {"tag": "1.2.5-testing.1", "labels": {"org.nethserver.min-core": "3.0.0", "org.nethserver.rootfull": "1"}},
                ],
                rootfull=True,
            ),
        ],
    }

    class MockRepoSession:
        def __init__(self):
            self.auth = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            for host, data in repodata_by_host.items():
                if host in url:
                    return FakeResponse(json.dumps(data), status_code=200)
            return FakeResponse("[]", status_code=200)

    with mock.patch.object(catalog, "get_http_session", return_value=MockRepoSession()):
        overview = resolver.build_overview(rdb, include_catalog=True, force_refresh=True)

    # 1. Repositories sorted strictly by numeric priority descending: subscription (100) > a_repo (90) > z_repo (50)
    assert [r["name"] for r in overview["repositories"]] == ["subscription", "a_repo", "z_repo"]

    # 2. Core modules (traefik) excluded from available_modules
    avail_by_src = {m["source"]: m for m in overview["available_modules"]}
    assert "ghcr.io/nethserver/traefik" not in avail_by_src
    glpi_mod = avail_by_src["ghcr.io/community/glpi"]

    # 3. Primary repo for GLPI is a_repo (P:90), AND z_repo (P:50) is preserved losslessly!
    assert glpi_mod["repository"] == "a_repo"
    assert [o["name"] for o in glpi_mod["repositories"]] == ["a_repo", "z_repo"]

    # 4. Rootfull freedom on subscribed cluster: NOT blocked, all versions kept, warning flagged!
    assert glpi_mod["rootfull"] is True
    assert glpi_mod["subscription_rootfull_warning"] is True
    assert [v["tag"] for v in glpi_mod["versions"]] == ["2.0.0", "1.2.0", "1.1.0"]

    inst_by_id = {i["id"]: i for i in overview["installed_apps"]}

    # 5. glpi1 pinned to z_repo on track 1.x -> update is 1.3.0 (NOT 2.1.0!), 2.1.0 still visible as out-of-track
    glpi1 = inst_by_id["glpi1"]
    assert glpi1["effective_repository"] == "z_repo"
    assert glpi1["repository_missing"] is False
    assert glpi1["update"] == "1.3.0"
    assert glpi1["testing_update"] == "1.2.5-testing.1"
    tags_glpi1 = {v["tag"]: v["in_track"] for v in glpi1["available_versions"]}
    assert tags_glpi1 == {"2.1.0": False, "1.3.0": True, "1.2.5-testing.1": True}

    # 6. glpi2 on node 2 (core 3.2.0) unpinned -> follows a_repo, filters out 2.0.0 (min-core 3.5.0) -> update is 1.2.0!
    glpi2 = inst_by_id["glpi2"]
    assert glpi2["effective_repository"] == "a_repo"
    assert glpi2["update"] == "1.2.0"
    assert [v["tag"] for v in glpi2["available_versions"]] == ["1.2.0"]

    # 7. mail1 pinned to 'default' seamlessly resolves to 'subscription' when subscribed
    mail1 = inst_by_id["mail1"]
    assert mail1["effective_repository"] == "subscription"
    assert mail1["repository_missing"] is False
    assert mail1["update"] == "1.1.0"

    # 8. orphan1 pinned to removed repo pauses updates cleanly instead of switching repos
    orphan1 = inst_by_id["orphan1"]
    assert orphan1["repository_missing"] is True
    assert orphan1["effective_repository"] is None
    assert orphan1["update"] == ""
    assert orphan1["available_versions"] == []


def test_real_catalog_snapshot_compatibility(tmp_path, monkeypatch):
    """Validate catalog enrichment against the real 240-app ns8-apps snapshot if present."""
    snapshot = REPO_ROOT.parent / "prototype" / "data" / "catalog-fallback.json"
    if not snapshot.is_file():
        pytest.skip("Real ns8-apps snapshot not present in parent workspace")

    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb, subscribed=True, core_ver="3.6.0")
    cfg = state.get_config(rdb)
    raw_text = snapshot.read_text(encoding="utf-8")

    class SnapshotSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            return FakeResponse(raw_text, status_code=200)

    with mock.patch.object(catalog, "get_http_session", return_value=SnapshotSession()):
        view = catalog.build_catalog_view(rdb, cfg, [], {}, semver.Version.parse("3.6.0"), True, force_refresh=True)

    assert view["fetch_error"] == ""
    assert len(view["forges"]) >= 10
    assert len(view["apps"]) >= 200
    qsum = view["quality_summary"]
    assert qsum["total_apps"] == len(view["apps"])
    assert qsum["gold"] > 0
    assert qsum["gold"] + qsum["silver"] + qsum["basic"] + qsum["unknown"] == qsum["total_apps"]
    # Verify every enriched app carries a non-empty display name, quality metrics, and no reserved forge slugs
    for app in view["apps"]:
        assert isinstance(app.get("name"), str) and len(app["name"]) > 0
        for v in app["variants"]:
            assert isinstance(v.get("quality"), dict)
            assert v["quality"]["grade"] in ("gold", "silver", "basic", "unknown")
    for forge in view["forges"]:
        assert forge["suggested_repo_name"] not in state.RESERVED_REPO_NAMES


def test_evaluate_variant_quality_gates_and_staleness():
    from datetime import datetime, timezone

    now = datetime(2026, 12, 9, 12, 0, 0, tzinfo=timezone.utc)
    gold_v = {
        "checks": {
            "topic": True,
            "categories": True,
            "logo": True,
            "screenshots": True,
            "description": True,
            "translations": True,
            "docs": True,
            "min_core": True,
            "license": True,
        },
        "released_at": "2026-11-20T00:00:00Z",
        "pushed_at": "2026-11-20T00:00:00Z",
        "archived": False,
        "testing": None,
        "tech": {
            "rootfull": False,
            "images": ["img1:1.0", "img2:1.0"],
            "volumes": ["data"],
            "tcp_ports": 1,
            "udp_ports": 0,
            "authorizations": ["self:selfadm", "traefik@node:routeadm"],
        },
    }
    qg = catalog.evaluate_variant_quality(gold_v, now=now)
    assert qg["passed"] == 9
    assert qg["total"] == 9
    assert qg["percent"] == 100
    assert qg["grade"] == "gold"
    assert qg["missing"] == []
    assert qg["is_stale"] is False
    assert qg["activity_status"] == "active"
    assert qg["authorizations_count"] == 1
    assert qg["images_count"] == 2

    # Stale (>365d since release) without testing release -> is_stale=True
    stale_v = dict(gold_v, released_at="2025-01-01T00:00:00Z", checks={"docs": True, "logo": True, "topic": False, "screenshots": False})
    qs = catalog.evaluate_variant_quality(stale_v, now=now)
    assert qs["grade"] == "basic"
    assert qs["is_stale"] is True
    assert qs["activity_status"] == "stale"
    assert qs["missing"] == ["screenshots", "topic"]

    # Active testing release prevents stale flag (aligned with ns8-apps app.js)
    testing_v = dict(stale_v, testing="2.0.0-testing.1")
    qt = catalog.evaluate_variant_quality(testing_v, now=now)
    assert qt["is_stale"] is False
    assert qt["activity_status"] == "active"

    # Archived overrides everything
    arch_v = dict(gold_v, archived=True)
    qa = catalog.evaluate_variant_quality(arch_v, now=now)
    assert qa["activity_status"] == "archived"
    assert qa["is_stale"] is False


def test_screenshot_url_sanitization_natural_sort_and_local_repo_enrichment(tmp_path, monkeypatch):
    # 1. Percent-encode spaces/parens, reject javascript:/control chars, deduplicate, and sort naturally
    raw_shots = [
        "https://forge.example.org/ns8/updates/app/screenshots/Image 10.png",
        "https://forge.example.org/ns8/updates/app/screenshots/Image 2.png",
        "https://forge.example.org/ns8/updates/app/screenshots/Image 1.png",
        "https://forge.example.org/ns8/updates/app/screenshots/Image 1.png",
        "https://forge.example.org/ns8/updates/app/screenshots/shot(a).png",
        "javascript:alert(1)",
        "ftp://bad.example.org/shot.png",
    ]
    cleaned = catalog.normalize_screenshot_urls(raw_shots)
    assert cleaned == [
        "https://forge.example.org/ns8/updates/app/screenshots/Image%201.png",
        "https://forge.example.org/ns8/updates/app/screenshots/Image%202.png",
        "https://forge.example.org/ns8/updates/app/screenshots/Image%2010.png",
        "https://forge.example.org/ns8/updates/app/screenshots/shot%28a%29.png",
    ]

    # 2. Absolute screenshot URLs in repodata.json must be preserved (not double-prefixed)
    pkg = _make_sample_repodata_pkg("demo", "Demo", "ghcr.io/example/demo", ["1.0.0"])
    pkg["screenshots"] = [
        "screenshots/03-third.png",
        "screenshots/01-first.png",
        "https://cdn.example.org/demo/02-second.png",
    ]
    parsed_mods = resolver._parse_repository_metadata(
        "custom",
        "https://repo.example.org/ns8/",
        "",
        json.dumps([pkg]),
    )
    assert parsed_mods[0]["screenshots"] == [
        "https://repo.example.org/ns8/demo/screenshots/01-first.png",
        "https://cdn.example.org/demo/02-second.png",
        "https://repo.example.org/ns8/demo/screenshots/03-third.png",
    ]

    # 3. Catalog variant adopts richer screenshot set from an enabled cluster repo when catalog lags
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb)
    cfg = state.set_config(rdb, catalog_enabled=True, cve_enabled=False)
    sample_cat = {
        "forges": [{"id": "custom", "name": "Custom", "kind": "community", "url": "https://repo.example.org/ns8/", "app_count": 1}],
        "apps": [
            {
                "id": "demo",
                "variants": [
                    {
                        "name": "Demo",
                        "developer": "example",
                        "source": "ghcr.io/example/demo",
                        "forges": ["custom"],
                        "stable": "1.0.0",
                        "screenshots": ["https://repo.example.org/ns8/demo/screenshots/01-first.png"],
                    }
                ],
            }
        ],
    }

    class CatSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            return FakeResponse(json.dumps(sample_cat), status_code=200)

    with mock.patch.object(catalog, "get_http_session", return_value=CatSession()):
        view = catalog.build_catalog_view(
            rdb,
            cfg,
            [],
            {},
            semver.Version.parse("3.6.0"),
            False,
            force_refresh=True,
            repo_screenshots_by_source={"ghcr.io/example/demo": parsed_mods[0]["screenshots"]},
        )
    assert len(view["apps"][0]["variants"][0]["screenshots"]) == 3
    assert view["apps"][0]["variants"][0]["screenshots"][0].endswith("01-first.png")


def test_cvescan_compaction_matching_disabled_mode_and_overview_linkage(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb, subscribed=True, core_ver="3.6.0")

    # 1. Disabled CVE scanner must make zero HTTP requests
    cfg_off = state.set_config(rdb, catalog_enabled=False, cve_enabled=False)
    with mock.patch.object(catalog, "get_http_session", side_effect=AssertionError("Should not fetch")):
        meta_off, idx_off = cvescan.build_cve_context(rdb, cfg_off)
    assert meta_off["enabled"] is False
    assert idx_off is None

    # 2. Dashboard URL & deep-link derivation
    assert (
        cvescan.derive_dashboard_url("https://bls-isp.github.io/ns8-cveScan/cve-report.json")
        == "https://bls-isp.github.io/ns8-cveScan/"
    )
    assert (
        cvescan.build_app_report_url("https://bls-isp.github.io/ns8-cveScan/", "BLS-ISP", "proxmox")
        == "https://bls-isp.github.io/ns8-cveScan/#/app/BLS-ISP/proxmox"
    )
    assert (
        cvescan.build_forge_report_url("https://bls-isp.github.io/ns8-cveScan/", "BLS-ISP")
        == "https://bls-isp.github.io/ns8-cveScan/#/apps?forge=BLS-ISP"
    )

    # 3. Full end-to-end linkage across repositories, catalog variants, available modules, and installed instances
    rdb.hset(
        "cluster/repository/subscription",
        mapping={"url": "https://subscription.nethserver.com/distfeed/", "status": "1", "testing": "0"},
    )
    rdb.hset(
        "cluster/repository/bls-isp",
        mapping={"url": "https://raw.githubusercontent.com/BLS-ISP/ns8-nethforge/repomd/ns8/updates/", "status": "1", "testing": "0"},
    )
    rdb.hset("cluster/module_node", mapping={"proxmox1": "1", "mail1": "1"})
    rdb.hset("module/proxmox1/environment", mapping={"IMAGE_URL": "ghcr.io/bls-isp/proxmox:1.0.0", "IMAGE_DIGEST": "sha256:p1"})
    rdb.hset("module/mail1/environment", mapping={"IMAGE_URL": "ghcr.io/nethserver/mail:1.5.0", "IMAGE_DIGEST": "sha256:m1"})

    state.set_config(rdb, catalog_enabled=True, cve_enabled=True)

    sample_cve_report = {
        "schema_version": "1.0.0",
        "generated_at": "2026-12-09T17:52:28+00:00",
        "scanner": {"tool": "trivy", "version": "0.61.0", "db_updated_at": "2026-12-09T12:00:00Z", "kev_enabled": True},
        "summary": {
            "forges_total": 2,
            "apps_total": 2,
            "variants_total": 2,
            "images_total": 2,
            "images_scanned": 2,
            "images_pending": 0,
            "images_failed": 0,
            "apps_with_critical": 1,
            "apps_with_high": 1,
            "apps_with_kev": 1,
            "apps_clean": 1,
            "apps_incomplete": 0,
            "unique_cves": 2,
            "unique_kev_cves": 1,
            "severity_totals": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0},
            "fixable_totals": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0},
        },
        "forges": [
            {
                "id": "nethserver",
                "name": "NethServer (default)",
                "kind": "official",
                "url": "https://distfeed.nethserver.org/ns8/updates/",
                "alt_url": None,
                "homepage": "https://github.com/NethServer/ns8-repomd",
                "repodata_status": "ok",
                "app_count": 1,
            },
            {
                "id": "BLS-ISP",
                "name": "BLS-ISP/ns8-nethforge",
                "kind": "community",
                "url": "https://raw.githubusercontent.com/BLS-ISP/ns8-nethforge/repomd/ns8/updates/",
                "alt_url": None,
                "homepage": "https://github.com/BLS-ISP/ns8-nethforge",
                "repodata_status": "ok",
                "app_count": 1,
            },
        ],
        "cves": {
            "CVE-2026-9999": {
                "id": "CVE-2026-9999",
                "severity": "HIGH",
                "cvss_score": 8.1,
                "title": "Sample high vulnerability",
                "primary_url": "https://avd.aquasec.com/nvd/cve-2026-9999",
                "kev": False,
            },
            "CVE-2026-0001": {
                "id": "CVE-2026-0001",
                "severity": "CRITICAL",
                "cvss_score": 9.8,
                "title": "Actively exploited RCE",
                "primary_url": "https://avd.aquasec.com/nvd/cve-2026-0001",
                "kev": True,
                "kev_ransomware": "Known",
            },
        },
        "images": {
            "docker.io/bls/proxmox-proxy:1.0": {
                "ref": "docker.io/bls/proxmox-proxy:1.0",
                "status": "scanned",
                "os": "debian 12",
                "scanned_at": "2026-12-09T17:50:00+00:00",
                "counts": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 2, "fixable": 2, "kev": 1},
                "cve_ids": ["CVE-2026-9999", "CVE-2026-0001"],
            },
            "ghcr.io/nethserver/mail-postfix:1.5": {
                "ref": "ghcr.io/nethserver/mail-postfix:1.5",
                "status": "scanned",
                "os": "alpine 3.21",
                "scanned_at": "2026-12-09T17:51:00+00:00",
                "counts": {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 0, "fixable": 0, "kev": 0},
                "cve_ids": [],
            },
        },
        "apps": [
            {
                "id": "proxmox",
                "module_id": "proxmox",
                "name": "Proxmox",
                "developer": "BLS-ISP",
                "kind": "community",
                "forges": ["BLS-ISP"],
                "source": "ghcr.io/bls-isp/proxmox",
                "scanned_version": "1.1.0",
                "status": "scanned",
                "images": ["docker.io/bls/proxmox-proxy:1.0"],
                "versions_scanned": [
                    {
                        "tag": "1.1.0",
                        "channel": "stable",
                        "status": "scanned",
                        "images": ["docker.io/bls/proxmox-proxy:1.0"],
                        "counts": {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 0, "unique_cves": 0, "fixable": 0, "kev": 0},
                        "max_cvss": None,
                        "max_severity": "NONE",
                    },
                    {
                        "tag": "1.0.0",
                        "channel": "stable",
                        "status": "scanned",
                        "images": ["docker.io/bls/proxmox-proxy:1.0"],
                        "counts": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 2, "unique_cves": 2, "fixable": 2, "kev": 1},
                        "max_cvss": 9.8,
                        "max_severity": "CRITICAL",
                    },
                ],
                "counts": {"CRITICAL": 1, "HIGH": 1, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 2, "unique_cves": 2, "fixable": 2, "kev": 1},
                "max_cvss": 9.8,
                "max_severity": "CRITICAL",
                "kev_cve_ids": ["CVE-2026-0001"],
            },
            {
                "id": "mail",
                "module_id": "mail",
                "name": "Mail",
                "developer": "NethServer",
                "kind": "official",
                "forges": ["nethserver"],
                "source": "ghcr.io/nethserver/mail",
                "scanned_version": "1.5.0",
                "status": "scanned",
                "images": ["ghcr.io/nethserver/mail-postfix:1.5"],
                "versions_scanned": [
                    {
                        "tag": "1.5.0",
                        "channel": "stable",
                        "status": "scanned",
                        "images": ["ghcr.io/nethserver/mail-postfix:1.5"],
                        "counts": {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 0, "unique_cves": 0, "fixable": 0, "kev": 0},
                        "max_cvss": None,
                        "max_severity": "NONE",
                    }
                ],
                "counts": {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "UNKNOWN": 0, "total": 0, "unique_cves": 0, "fixable": 0, "kev": 0},
                "max_cvss": None,
                "max_severity": "NONE",
                "kev_cve_ids": [],
            },
        ],
    }

    sample_catalog = {
        "generated_at": "2026-12-09T16:00:00Z",
        "forges": [
            {"id": "nethserver", "name": "NethServer", "kind": "official", "url": "https://distfeed.nethserver.org/ns8/updates/", "app_count": 1},
            {"id": "BLS-ISP", "name": "BLS-ISP", "kind": "community", "url": "https://raw.githubusercontent.com/BLS-ISP/ns8-nethforge/repomd/ns8/updates/", "app_count": 1},
        ],
        "apps": [
            {
                "id": "proxmox",
                "official": False,
                "categories": ["system_administration"],
                "variants": [
                    {
                        "name": "Proxmox",
                        "developer": "BLS-ISP",
                        "module_id": "proxmox",
                        "source": "ghcr.io/bls-isp/proxmox",
                        "forges": ["BLS-ISP"],
                        "stable": "1.1.0",
                        "checks": {"docs": True, "logo": True},
                    }
                ],
            }
        ],
    }

    repodata_by_host = {
        "subscription.nethserver.com": [
            _make_sample_repodata_pkg("mail", "Mail", "ghcr.io/nethserver/mail", ["1.5.0"]),
        ],
        "raw.githubusercontent.com": [
            _make_sample_repodata_pkg("proxmox", "Proxmox", "ghcr.io/bls-isp/proxmox", ["1.1.0", "1.0.0"]),
        ],
    }

    class MockFullSession:
        def __init__(self):
            self.auth = None

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            if "cve-report.json" in url:
                return FakeResponse(json.dumps(sample_cve_report), status_code=200)
            if "catalog.json" in url:
                return FakeResponse(json.dumps(sample_catalog), status_code=200)
            for host, data in repodata_by_host.items():
                if host in url:
                    return FakeResponse(json.dumps(data), status_code=200)
            return FakeResponse("[]", status_code=200)

    with mock.patch.object(catalog, "get_http_session", return_value=MockFullSession()):
        overview = resolver.build_overview(rdb, include_catalog=True, force_refresh=True)

    assert overview["cve"]["enabled"] is True
    assert overview["cve"]["fetch_error"] == ""
    assert overview["cve"]["summary"]["apps_with_kev"] == 1

    # Repositories directly linked to ns8-cveScan forge reports (including subscription -> nethserver!)
    repos_by_name = {r["name"]: r for r in overview["repositories"]}
    assert repos_by_name["subscription"]["cve"]["forge_id"] == "nethserver"
    assert repos_by_name["subscription"]["cve"]["risk_level"] == "clean"
    assert repos_by_name["bls-isp"]["cve"]["forge_id"] == "BLS-ISP"
    assert repos_by_name["bls-isp"]["cve"]["apps_with_kev"] == 1
    assert repos_by_name["bls-isp"]["cve"]["report_url"] == "https://bls-isp.github.io/ns8-cveScan/#/apps?forge=BLS-ISP"

    # Catalog variant enriched with CVE data + top_cves sorted KEV first + direct repo_links
    p_var = overview["catalog"]["apps"][0]["variants"][0]
    assert p_var["cve"]["risk_level"] == "kev"
    assert p_var["cve"]["top_cves"][0]["id"] == "CVE-2026-0001"
    assert p_var["cve"]["top_cves"][0]["kev"] is True
    assert p_var["cve"]["repo_links"][0]["forge_id"] == "BLS-ISP"
    assert p_var["cve"]["repo_links"][0]["report_url"] == "https://bls-isp.github.io/ns8-cveScan/#/apps?forge=BLS-ISP"
    assert overview["catalog"]["quality_summary"]["cve_with_kev"] == 1

    # Installed instance matched to exact installed tag 1.0.0 AND upgrade candidate 1.1.0 shows clean CVE summary
    inst_by_id = {i["id"]: i for i in overview["installed_apps"]}
    assert inst_by_id["proxmox1"]["cve"]["version_match"] == "exact"
    assert inst_by_id["proxmox1"]["cve"]["counts"]["kev"] == 1
    assert inst_by_id["proxmox1"]["available_versions"][0]["tag"] == "1.1.0"
    assert inst_by_id["proxmox1"]["available_versions"][0]["cve"]["risk_level"] == "clean"
    assert inst_by_id["mail1"]["cve"]["risk_level"] == "clean"

    # Cache hit works without HTTP & clear_caches deletes cve_cache
    assert rdb.exists(state.key_cve_cache()) == 1
    assert state.clear_caches(rdb) >= 2
    assert rdb.exists(state.key_cve_cache()) == 0


def _run_action_script(script_path, rdb, stdin_obj=None):
    _install_fake_agent(rdb)
    stdout_buf = io.StringIO()
    stdin_buf = io.StringIO(json.dumps(stdin_obj) if stdin_obj is not None else "{}")
    exit_code = 0
    with mock.patch.object(sys, "stdin", stdin_buf), mock.patch.object(sys, "stdout", stdout_buf):
        try:
            runpy.run_path(str(script_path), run_name="__main__")
        except SystemExit as ex:
            exit_code = int(ex.code or 0)
    raw = stdout_buf.getvalue().strip()
    return exit_code, json.loads(raw) if raw else None


def test_actions_and_json_schemas(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_STATE_DIR", str(tmp_path))
    monkeypatch.setenv("MODULE_ID", "betterrepo1")
    rdb = FakeRedis()
    _seed_cluster(rdb)
    rdb.hset("cluster/repository/default", mapping={"url": "https://distfeed.nethserver.org/ns8/updates/", "status": "1", "testing": "0"})
    rdb.hset("cluster/module_node", "glpi1", "1")
    rdb.hset("module/glpi1/environment", mapping={"IMAGE_URL": "ghcr.io/community/glpi:1.0.0", "IMAGE_DIGEST": "sha256:1"})

    # Validate every JSON Schema file is valid Draft-07
    for schema_path in ACTIONS_DIR.rglob("validate-*.json"):
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        jsonschema.Draft7Validator.check_schema(schema)

    # create-module/20initialize
    rc, _ = _run_action_script(ACTIONS_DIR / "create-module" / "20initialize", rdb, {})
    assert rc == 0

    # configure-module validation rejection on http:// URL
    rc, errs = _run_action_script(
        ACTIONS_DIR / "configure-module" / "10validate",
        rdb,
        {"catalog_url": "http://insecure.example.org/catalog.json"},
    )
    assert rc == 2
    assert errs[0]["error"] == "invalid_catalog_url"

    # configure-module validation rejection on http:// cve_url
    rc, errs = _run_action_script(
        ACTIONS_DIR / "configure-module" / "10validate",
        rdb,
        {"cve_url": "http://insecure.example.org/cve-report.json"},
    )
    assert rc == 2
    assert errs[0]["error"] == "invalid_cve_url"

    # configure-module valid
    cfg_payload = {
        "catalog_enabled": False,
        "catalog_url": "",
        "cve_enabled": False,
        "cve_url": "",
        "show_testing_by_default": True,
        "auto_pin_on_install": True,
    }
    jsonschema.validate(cfg_payload, json.loads((ACTIONS_DIR / "configure-module" / "validate-input.json").read_text()))
    rc, _ = _run_action_script(ACTIONS_DIR / "configure-module" / "10validate", rdb, cfg_payload)
    assert rc == 0
    rc, out = _run_action_script(ACTIONS_DIR / "configure-module" / "20configure", rdb, cfg_payload)
    assert rc == 0
    assert out["catalog_enabled"] is False

    # get-configuration output schema
    rc, cfg_out = _run_action_script(ACTIONS_DIR / "get-configuration" / "20read", rdb)
    assert rc == 0
    jsonschema.validate(cfg_out, json.loads((ACTIONS_DIR / "get-configuration" / "validate-output.json").read_text()))

    # set-repo-priority
    prio_req = {"name": "default", "priority": 120}
    jsonschema.validate(prio_req, json.loads((ACTIONS_DIR / "set-repo-priority" / "validate-input.json").read_text()))
    rc, _ = _run_action_script(ACTIONS_DIR / "set-repo-priority" / "10validate", rdb, prio_req)
    assert rc == 0
    rc, prio_out = _run_action_script(ACTIONS_DIR / "set-repo-priority" / "20update", rdb, prio_req)
    assert rc == 0
    jsonschema.validate(prio_out, json.loads((ACTIONS_DIR / "set-repo-priority" / "validate-output.json").read_text()))
    assert prio_out["priority"] == 120

    # set-instance-policy
    pol_req = {"instance": "glpi1", "repository": "default", "version_track": "1.x"}
    jsonschema.validate(pol_req, json.loads((ACTIONS_DIR / "set-instance-policy" / "validate-input.json").read_text()))
    rc, _ = _run_action_script(ACTIONS_DIR / "set-instance-policy" / "10validate", rdb, pol_req)
    assert rc == 0
    rc, pol_out = _run_action_script(ACTIONS_DIR / "set-instance-policy" / "20update", rdb, pol_req)
    assert rc == 0
    jsonschema.validate(pol_out, json.loads((ACTIONS_DIR / "set-instance-policy" / "validate-output.json").read_text()))

    # get-overview output schema (with catalog disabled, mocking empty default repo)
    class EmptyRepoSession:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url, **kw):
            return FakeResponse("[]", status_code=200)

    with mock.patch.object(catalog, "get_http_session", return_value=EmptyRepoSession()):
        rc, ov_out = _run_action_script(
            ACTIONS_DIR / "get-overview" / "20read",
            rdb,
            {"include_catalog": True, "force_refresh": False},
        )
    assert rc == 0
    jsonschema.validate(ov_out, json.loads((ACTIONS_DIR / "get-overview" / "validate-output.json").read_text()))

    # refresh-cache
    rc, ref_out = _run_action_script(ACTIONS_DIR / "refresh-cache" / "20clear", rdb)
    assert rc == 0
    jsonschema.validate(ref_out, json.loads((ACTIONS_DIR / "refresh-cache" / "validate-output.json").read_text()))

    # module-dump-state + restore-module + clone-module
    rc, _ = _run_action_script(BIN_DIR / "module-dump-state", rdb)
    assert rc == 0
    assert (tmp_path / state.STATE_FILE_NAME).is_file()
    rdb_restored = FakeRedis()
    rc, _ = _run_action_script(ACTIONS_DIR / "restore-module" / "50restore", rdb_restored)
    assert rc == 0
    assert state.get_repo_priorities(rdb_restored) == {"default": "120"}

    rdb_cloned = FakeRedis()
    monkeypatch.setenv("MODULE_ID", "betterrepo2")
    rc, _ = _run_action_script(ACTIONS_DIR / "clone-module" / "50restore", rdb_cloned)
    assert rc == 0
    assert state.get_repo_priorities(rdb_cloned) == {"default": "120"}


def test_repo_integrity_lf_pycompile_json_and_i18n():
    # 1. Never override built-in get-status; require yarn.lock, favicon.ico, and 9/9 ns8-apps qualifiers
    assert not (ACTIONS_DIR / "get-status").exists()
    assert (UI_DIR / "yarn.lock").is_file()
    assert (UI_DIR / "public" / "favicon.ico").is_file()
    assert (REPO_ROOT / "LICENSE").is_file()

    meta = json.loads((UI_DIR / "public" / "metadata.json").read_text(encoding="utf-8"))
    standard_cats = {
        "core", "development", "collaboration", "system_administration", "office",
        "documentation", "database", "storage", "monitoring", "web", "communication",
        "security", "multimedia",
    }
    assert meta["source"] == "ghcr.io/bls-isp/betterrepo"
    assert len(meta["description"]["en"]) >= 60
    assert len(meta["description"]) > 1
    assert meta["categories"] and all(c in standard_cats for c in meta["categories"])
    assert meta["docs"].get("documentation_url") and meta["docs"].get("bug_url") and meta["docs"].get("code_url")
    assert "org.nethserver.min-core=" in (REPO_ROOT / "build-images.sh").read_text(encoding="utf-8")
    assert (UI_DIR / "src" / "assets" / "module_default_logo.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")

    # 2. Enforce LF line endings on imageroot/**, build-images.sh, tests/**
    lf_targets = (
        list((REPO_ROOT / "imageroot").rglob("*"))
        + list((REPO_ROOT / "tests").rglob("*"))
        + [REPO_ROOT / "build-images.sh"]
    )
    for path in lf_targets:
        if path.is_file() and "__pycache__" not in path.parts:
            data = path.read_bytes()
            assert b"\r\n" not in data, f"CRLF detected in {path}"

    # 3. Compile every Python file and executable action script
    py_files = list(PYPKG_DIR.rglob("*.py")) + [BIN_DIR / "module-dump-state"]
    for action_file in ACTIONS_DIR.rglob("*"):
        if action_file.is_file() and not action_file.suffix:
            py_files.append(action_file)
    for pf in py_files:
        py_compile.compile(str(pf), doraise=True)

    # 4. Zero duplicate JSON keys across all JSON files
    def no_dups_hook(pairs):
        obj = {}
        for k, v in pairs:
            assert k not in obj, f"Duplicate JSON key: {k}"
            obj[k] = v
        return obj

    json_files = (
        list(ACTIONS_DIR.rglob("*.json"))
        + list((UI_DIR / "public").rglob("*.json"))
        + [UI_DIR / "package.json"]
    )
    for jf in json_files:
        json.loads(jf.read_text(encoding="utf-8"), object_pairs_hook=no_dups_hook)

    # 5. Exact key & placeholder parity between EN and DE translations
    def flatten(d, prefix=""):
        out = {}
        for k, v in d.items():
            full = f"{prefix}.{k}" if prefix else k
            if isinstance(v, dict):
                out.update(flatten(v, full))
            else:
                out[full] = v
        return out

    en = flatten(json.loads((UI_DIR / "public" / "i18n" / "en" / "translation.json").read_text(encoding="utf-8")))
    de = flatten(json.loads((UI_DIR / "public" / "i18n" / "de" / "translation.json").read_text(encoding="utf-8")))
    assert set(en.keys()) == set(de.keys())

    ph_re = re.compile(r"\{([a-zA-Z0-9_]+)\}")
    for key in en:
        assert set(ph_re.findall(str(en[key]))) == set(ph_re.findall(str(de[key]))), f"Placeholder mismatch in {key}"

    # 6. Verify every static $t('...') / $tc('...') in ui/src exists in en translation
    t_call_re = re.compile(r"(?<!core\.)\$tc?\(\s*['\"]([a-zA-Z0-9_.-]+)['\"]\s*[,)]")
    for src_file in (UI_DIR / "src").rglob("*"):
        if src_file.suffix not in (".vue", ".js"):
            continue
        text = src_file.read_text(encoding="utf-8")
        for key in t_call_re.findall(text):
            assert key in en, f"Missing translation key '{key}' referenced in {src_file}"
