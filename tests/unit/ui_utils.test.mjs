/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
import test from "node:test";
import assert from "node:assert/strict";

import {
  buildTrackFromMode,
  compareSemver,
  inferModeFromTrack,
  isValidVersionTrack,
  parseSemverTag,
  trackForTargetVersion,
} from "../../ui/src/utils/versionTrack.js";
import { isSafeHttpUrl, isSafeHttpsUrl } from "../../ui/src/utils/safeUrl.js";
import appPermissionsMixin from "../../ui/src/mixins/appPermissions.js";
import {
  getOrderedCheckKeys,
  getVariantQuality,
  recommendedVariantIndex,
  variantHasHealthAlert,
} from "../../ui/src/utils/qualityGates.js";

test("compareSemver follows SemVer 2.0.0 prerelease precedence", () => {
  assert.ok(compareSemver("1.0.0-beta.10", "1.0.0-beta.2") > 0);
  assert.ok(compareSemver("1.0.0-beta.2", "1.0.0-beta.10") < 0);
  assert.ok(compareSemver("1.0.0-rc.1", "1.0.0-beta.10") > 0);
  assert.ok(compareSemver("1.0.0-alpha", "1.0.0-1") > 0);
  assert.ok(compareSemver("1.0.0-alpha.1", "1.0.0-alpha") > 0);
  assert.ok(compareSemver("1.0.0", "1.0.0-rc.1") > 0);
  assert.equal(compareSemver("1.2.3-beta.1", "1.2.3-beta.1"), 0);
});

test("version track parsing, building, and target transitions", () => {
  assert.deepEqual(parseSemverTag("2.4.1-beta.2"), {
    major: 2,
    minor: 4,
    patch: 1,
    prerelease: "beta.2",
  });
  assert.equal(parseSemverTag("latest"), null);

  assert.equal(isValidVersionTrack(""), true);
  assert.equal(isValidVersionTrack("1.x"), true);
  assert.equal(isValidVersionTrack("1.2.x"), true);
  assert.equal(isValidVersionTrack("=1.2.3"), true);
  assert.equal(isValidVersionTrack("1.2"), false);
  assert.equal(isValidVersionTrack("=bad"), false);

  assert.equal(buildTrackFromMode("latest", "1.2.3"), "");
  assert.equal(buildTrackFromMode("major", "1.2.3"), "1.x");
  assert.equal(buildTrackFromMode("minor", "1.2.3"), "1.2.x");
  assert.equal(buildTrackFromMode("pin", "1.2.3"), "=1.2.3");

  assert.equal(inferModeFromTrack("", "1.2.3"), "latest");
  assert.equal(inferModeFromTrack("1.x", "1.2.3"), "major");
  assert.equal(inferModeFromTrack("1.2.x", "1.2.3"), "minor");
  assert.equal(inferModeFromTrack("=1.2.3", "1.2.3"), "pin");
  assert.equal(inferModeFromTrack("2.x", "1.2.3"), "custom");

  assert.equal(trackForTargetVersion("1.x", "2.0.0"), "2.x");
  assert.equal(trackForTargetVersion("1.2.x", "1.3.4"), "1.3.x");
  assert.equal(trackForTargetVersion("=1.2.3", "1.2.4"), "=1.2.4");
});

test("safeUrl accepts clean http(s) URLs and rejects unsafe schemes or chars", () => {
  assert.equal(isSafeHttpUrl("https://nethserver.github.io/ns8-apps/catalog.json"), true);
  assert.equal(isSafeHttpUrl("http://192.168.1.10/repo/"), true);
  assert.equal(isSafeHttpsUrl("http://192.168.1.10/repo/"), false);
  assert.equal(isSafeHttpsUrl("https://example.org/catalog.json"), true);
  assert.equal(isSafeHttpUrl("javascript:alert(1)"), false);
  assert.equal(isSafeHttpUrl("data:text/html,<script>"), false);
  assert.equal(isSafeHttpUrl("https://example.org/a'b"), false);
  assert.equal(isSafeHttpUrl("https://example.org/a b"), false);
});

test("appPermissions resolves rootfull first, drops self:selfadm, and honors last-wins selectors", () => {
  const ctx = {
    ...appPermissionsMixin.methods,
    $te: (k) =>
      k === "permissions.roles.traefik_routeadm" ||
      k === "permissions.roles.node_fwadm" ||
      k === "permissions.scopes.node" ||
      k === "permissions.targets.node",
    $t: (k, params = {}) => `${k}:${JSON.stringify(params)}`,
  };

  const perms = ctx.resolveAppPermissions(true, [
    "self:selfadm",
    "traefik@node:certadm",
    "traefik@node:routeadm",
    "1:fwadm",
  ]);

  assert.equal(perms.length, 3);
  assert.equal(perms[0].raw, "org.nethserver.rootfull");
  assert.equal(perms[0].elevated, true);
  assert.equal(perms[1].raw, "traefik@node:routeadm");
  assert.equal(perms[2].raw, "1:fwadm");
});

test("qualityGates grades variants, detects staleness, and recommends best variant", () => {
  const now = Date.parse("2026-12-09T12:00:00Z");
  const fullChecks = {
    topic: true,
    categories: true,
    logo: true,
    screenshots: true,
    description: true,
    translations: true,
    docs: true,
    min_core: true,
    license: true,
  };
  assert.deepEqual(getOrderedCheckKeys({ topic: true, docs: true, logo: false }), [
    "docs",
    "logo",
    "topic",
  ]);

  const gold = getVariantQuality(
    {
      checks: fullChecks,
      released_at: "2026-11-20T00:00:00Z",
      archived: false,
      testing: null,
    },
    now
  );
  assert.equal(gold.passed, 9);
  assert.equal(gold.grade, "gold");
  assert.equal(gold.is_stale, false);
  assert.equal(gold.activity_status, "active");

  const stale = getVariantQuality(
    {
      checks: { ...fullChecks, topic: false, screenshots: false },
      released_at: "2024-06-01T00:00:00Z",
      archived: false,
      testing: null,
    },
    now
  );
  assert.equal(stale.grade, "silver");
  assert.equal(stale.is_stale, true);
  assert.equal(stale.activity_status, "stale");
  assert.equal(variantHasHealthAlert({ ...stale, quality: stale }), true);

  // Active testing release prevents staleness
  const activeTesting = getVariantQuality(
    {
      checks: fullChecks,
      released_at: "2024-06-01T00:00:00Z",
      archived: false,
      testing: "2.0.0-testing.1",
    },
    now
  );
  assert.equal(activeTesting.is_stale, false);
  assert.equal(activeTesting.activity_status, "active");

  // Variant recommendation prefers healthy non-archived 9/9 variant over archived or low-score variant
  const best = recommendedVariantIndex([
    { kind: "community", archived: true, checks: fullChecks, stable: "1.0.0", rootfull: false },
    { kind: "community", archived: false, checks: { docs: true, topic: false }, stable: "1.0.0", rootfull: true },
    { kind: "community", archived: false, checks: fullChecks, stable: "1.0.0", rootfull: false, stars: 5 },
  ]);
  assert.equal(best, 2);
});
