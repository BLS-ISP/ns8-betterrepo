/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

export const CHECK_ORDER = [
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
];

export const STALE_RELEASE_DAYS = 365;
export const ACTIVE_RELEASE_DAYS = 90;
export const QUALITY_GUIDE_URL =
  "https://github.com/NethServer/ns8-apps#quality-score";

function daysSince(isoDate, nowMs = Date.now()) {
  if (!isoDate || typeof isoDate !== "string") {
    return null;
  }
  const ts = Date.parse(isoDate);
  if (Number.isNaN(ts)) {
    return null;
  }
  return Math.max(0, Math.floor((nowMs - ts) / 86400000));
}

export function getOrderedCheckKeys(checks) {
  if (!checks || typeof checks !== "object") {
    return [];
  }
  const ordered = CHECK_ORDER.filter((k) =>
    Object.prototype.hasOwnProperty.call(checks, k)
  );
  for (const k of Object.keys(checks).sort()) {
    if (!ordered.includes(k)) {
      ordered.push(k);
    }
  }
  return ordered;
}

/**
 * Return normalized quality-gate metrics for a catalog variant.
 * Uses backend-computed `variant.quality` when available, with a deterministic
 * client-side fallback matching NethServer/ns8-apps compliance & staleness rules.
 */
export function getVariantQuality(variant, nowMs = Date.now()) {
  if (!variant || typeof variant !== "object") {
    return {
      passed: 0,
      total: 0,
      percent: 0,
      grade: "unknown",
      passed_checks: [],
      missing: [],
      is_stale: false,
      activity_status: "unknown",
      days_since_release: null,
      days_since_push: null,
      images_count: 0,
      volumes_count: 0,
      tcp_ports: 0,
      udp_ports: 0,
      authorizations_count: 0,
    };
  }
  if (variant.quality && typeof variant.quality.total === "number") {
    return variant.quality;
  }

  const checks = variant.checks || {};
  const keys = getOrderedCheckKeys(checks);
  const passedChecks = keys.filter((k) => Boolean(checks[k]));
  const missing = keys.filter((k) => !checks[k]);
  const total = keys.length;
  const passed = passedChecks.length;
  const percent = total > 0 ? Math.round((passed * 100) / total) : 0;

  let grade = "unknown";
  if (total > 0) {
    if (passed === total) {
      grade = "gold";
    } else if (percent >= 75) {
      grade = "silver";
    } else {
      grade = "basic";
    }
  }

  const daysSinceRelease = daysSince(variant.released_at, nowMs);
  const daysSincePush = daysSince(variant.pushed_at, nowMs);
  const archived = Boolean(variant.archived);
  const hasTesting = Boolean(variant.testing);
  const isStale = Boolean(
    !archived &&
      daysSinceRelease !== null &&
      daysSinceRelease > STALE_RELEASE_DAYS &&
      !hasTesting
  );

  let activityStatus = "unknown";
  if (archived) {
    activityStatus = "archived";
  } else if (isStale) {
    activityStatus = "stale";
  } else if (
    hasTesting ||
    (daysSinceRelease !== null && daysSinceRelease <= ACTIVE_RELEASE_DAYS)
  ) {
    activityStatus = "active";
  } else if (daysSinceRelease !== null) {
    activityStatus = "maintained";
  } else if (daysSincePush !== null) {
    if (daysSincePush <= ACTIVE_RELEASE_DAYS) {
      activityStatus = "active";
    } else if (daysSincePush <= STALE_RELEASE_DAYS) {
      activityStatus = "maintained";
    } else {
      activityStatus = "stale";
    }
  }

  const tech = variant.tech || {};
  const rawAuthz = Array.isArray(tech.authorizations)
    ? tech.authorizations
    : [];
  const authzCount = rawAuthz.filter(
    (a) => typeof a === "string" && a.trim() && a.trim() !== "self:selfadm"
  ).length;

  return {
    passed,
    total,
    percent,
    grade,
    passed_checks: passedChecks,
    missing,
    is_stale: isStale,
    activity_status: activityStatus,
    days_since_release: daysSinceRelease,
    days_since_push: daysSincePush,
    images_count: Array.isArray(tech.images) ? tech.images.length : 0,
    volumes_count: Array.isArray(tech.volumes) ? tech.volumes.length : 0,
    tcp_ports: Number(tech.tcp_ports) || 0,
    udp_ports: Number(tech.udp_ports) || 0,
    authorizations_count: authzCount,
  };
}

export function qualityGradeTagKind(grade) {
  if (grade === "gold") {
    return "green";
  }
  if (grade === "silver") {
    return "blue";
  }
  if (grade === "basic") {
    return "warm-gray";
  }
  return "gray";
}

export function activityTagKind(status) {
  if (status === "active") {
    return "teal";
  }
  if (status === "maintained") {
    return "blue";
  }
  if (status === "stale") {
    return "magenta";
  }
  if (status === "archived") {
    return "red";
  }
  return "gray";
}

export function variantHasHealthAlert(variant) {
  if (!variant) {
    return false;
  }
  const q = getVariantQuality(variant);
  return Boolean(
    variant.archived ||
      q.is_stale ||
      variant.rootfull ||
      variant.min_core_ok === false
  );
}

export function lastReleaseTimestamp(variant) {
  if (!variant) {
    return 0;
  }
  const raw = variant.released_at || variant.pushed_at || "";
  const ts = Date.parse(raw);
  return Number.isNaN(ts) ? 0 : ts;
}

export function scoreVariantRank(variant) {
  const q = getVariantQuality(variant);
  const kindBonus =
    variant.kind === "official" ? 300 : variant.kind === "nethforge" ? 150 : 0;
  const archivedPenalty = variant.archived ? -1000 : 0;
  const stalePenalty = q.is_stale ? -120 : 0;
  const rootlessBonus = variant.rootfull ? 0 : 40;
  const stableBonus = variant.stable ? 50 : 0;
  const qualityPoints = q.passed * 25;
  const starBonus = Math.min(30, Number(variant.stars) || 0);
  return (
    kindBonus +
    archivedPenalty +
    stalePenalty +
    rootlessBonus +
    stableBonus +
    qualityPoints +
    starBonus
  );
}

export function recommendedVariantIndex(variants) {
  if (!Array.isArray(variants) || variants.length === 0) {
    return 0;
  }
  let bestIdx = 0;
  let bestScore = scoreVariantRank(variants[0]);
  for (let i = 1; i < variants.length; i += 1) {
    const s = scoreVariantRank(variants[i]);
    if (s > bestScore) {
      bestScore = s;
      bestIdx = i;
    }
  }
  return bestIdx;
}
