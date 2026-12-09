/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

export const CVE_DEFAULT_URL =
  "https://bls-isp.github.io/ns8-cveScan/cve-report.json";
export const CVE_DEFAULT_DASHBOARD_URL =
  "https://bls-isp.github.io/ns8-cveScan/";

export const CVE_RISK_RANK = {
  clean: 0,
  no_images: 1,
  low: 2,
  medium: 3,
  high: 4,
  critical: 5,
  kev: 6,
  pending: 7,
  error: 8,
  unscanned: 9,
};

export function cveCounts(cve) {
  const c = (cve && cve.counts) || {};
  return {
    CRITICAL: Number(c.CRITICAL) || 0,
    HIGH: Number(c.HIGH) || 0,
    MEDIUM: Number(c.MEDIUM) || 0,
    LOW: Number(c.LOW) || 0,
    UNKNOWN: Number(c.UNKNOWN) || 0,
    total: Number(c.total) || 0,
    unique_cves: Number(c.unique_cves) || 0,
    fixable: Number(c.fixable) || 0,
    kev: Number(c.kev) || 0,
  };
}

export function cveRiskLevel(cve) {
  if (!cve || typeof cve !== "object") {
    return "unscanned";
  }
  if (typeof cve.risk_level === "string" && cve.risk_level) {
    return cve.risk_level;
  }
  const c = cveCounts(cve);
  if (c.kev > 0) {
    return "kev";
  }
  if (c.CRITICAL > 0) {
    return "critical";
  }
  if (c.HIGH > 0) {
    return "high";
  }
  if (c.MEDIUM > 0) {
    return "medium";
  }
  if (c.LOW > 0 || c.UNKNOWN > 0) {
    return "low";
  }
  if (cve.status === "scanned") {
    return "clean";
  }
  if (cve.status === "no_images") {
    return "no_images";
  }
  if (cve.status === "error") {
    return "error";
  }
  return "pending";
}

export function cveTagKind(cve) {
  const risk = cveRiskLevel(cve);
  if (risk === "kev" || risk === "critical") {
    return "red";
  }
  if (risk === "high") {
    return "magenta";
  }
  if (risk === "medium") {
    return "purple";
  }
  if (risk === "low") {
    return "blue";
  }
  if (risk === "clean") {
    return "green";
  }
  if (risk === "no_images") {
    return "teal";
  }
  return "gray";
}

export function cveSeverityTagKind(severity) {
  const s = String(severity || "").toUpperCase();
  if (s === "CRITICAL") {
    return "red";
  }
  if (s === "HIGH") {
    return "magenta";
  }
  if (s === "MEDIUM") {
    return "purple";
  }
  if (s === "LOW") {
    return "blue";
  }
  return "gray";
}

export function cveHasCriticalOrKev(cve) {
  if (!cve) {
    return false;
  }
  const c = cveCounts(cve);
  return c.kev > 0 || c.CRITICAL > 0;
}

export function cveHasHighOrCritical(cve) {
  if (!cve) {
    return false;
  }
  const c = cveCounts(cve);
  return c.kev > 0 || c.CRITICAL > 0 || c.HIGH > 0;
}

export function cveMatchesFilter(cve, filterMode) {
  if (!filterMode) {
    return true;
  }
  const risk = cveRiskLevel(cve);
  const c = cveCounts(cve);
  if (filterMode === "clean") {
    return risk === "clean" || risk === "no_images";
  }
  if (filterMode === "no_critical") {
    return (
      Boolean(cve) &&
      (cve.status === "scanned" ||
        cve.status === "partial" ||
        cve.status === "no_images") &&
      c.kev === 0 &&
      c.CRITICAL === 0
    );
  }
  if (filterMode === "kev") {
    return c.kev > 0;
  }
  if (filterMode === "critical") {
    return c.kev > 0 || c.CRITICAL > 0;
  }
  if (filterMode === "high_plus") {
    return c.kev > 0 || c.CRITICAL > 0 || c.HIGH > 0;
  }
  if (filterMode === "pending") {
    return (
      !cve ||
      cve.status === "pending" ||
      cve.status === "partial" ||
      cve.status === "error"
    );
  }
  return true;
}

/**
 * Deterministic comparator for sorting lowest CVE risk first.
 * Clean / 0-image apps sort first; unscanned/pending apps sort last.
 */
export function compareCveRiskAsc(cveA, cveB) {
  const rankA = CVE_RISK_RANK[cveRiskLevel(cveA)] ?? 9;
  const rankB = CVE_RISK_RANK[cveRiskLevel(cveB)] ?? 9;
  if (rankA !== rankB) {
    return rankA - rankB;
  }
  const ca = cveCounts(cveA);
  const cb = cveCounts(cveB);
  return (
    ca.kev - cb.kev ||
    ca.CRITICAL - cb.CRITICAL ||
    ca.HIGH - cb.HIGH ||
    ca.MEDIUM - cb.MEDIUM ||
    ca.total - cb.total
  );
}

/**
 * Format a compact, human-readable CVE badge string for cards and tables.
 */
export function formatCveShortLabel(cve, t) {
  if (!cve) {
    return "";
  }
  const risk = cveRiskLevel(cve);
  const c = cveCounts(cve);
  const partialSuffix = cve.status === "partial" ? " *" : "";

  if (c.kev > 0) {
    if (c.CRITICAL > 0) {
      return (
        t("cve.badge_kev_crit", {
          kev: c.kev,
          crit: c.CRITICAL,
        }) + partialSuffix
      );
    }
    return t("cve.badge_kev_only", { kev: c.kev }) + partialSuffix;
  }
  if (c.CRITICAL > 0) {
    if (c.HIGH > 0) {
      return (
        t("cve.badge_crit_high", {
          crit: c.CRITICAL,
          high: c.HIGH,
        }) + partialSuffix
      );
    }
    return t("cve.badge_crit_only", { crit: c.CRITICAL }) + partialSuffix;
  }
  if (c.HIGH > 0) {
    return t("cve.badge_high_only", { high: c.HIGH }) + partialSuffix;
  }
  if (c.MEDIUM > 0 || c.LOW > 0 || c.UNKNOWN > 0) {
    return t("cve.badge_med_low", { total: c.total }) + partialSuffix;
  }
  if (risk === "clean") {
    return t("cve.badge_clean");
  }
  if (risk === "no_images") {
    return t("cve.badge_no_images");
  }
  if (risk === "error") {
    return t("cve.badge_error");
  }
  return t("cve.badge_pending");
}

/**
 * Format a compact repository-level CVE badge for Repositories & Community Forges tables.
 */
export function formatRepoCveLabel(repoCve, t) {
  if (!repoCve) {
    return "";
  }
  const kevApps = Number(repoCve.apps_with_kev) || 0;
  const critApps = Number(repoCve.apps_with_critical) || 0;
  const highApps = Number(repoCve.apps_with_high) || 0;
  const scanned = Number(repoCve.apps_scanned) || 0;
  const partial = Number(repoCve.apps_partial) || 0;

  if (kevApps > 0) {
    return t("cve.repo_badge_kev", { kev: kevApps, crit: critApps });
  }
  if (critApps > 0) {
    return t("cve.repo_badge_crit", { crit: critApps });
  }
  if (highApps > 0) {
    return t("cve.repo_badge_high", { high: highApps });
  }
  if (
    scanned > 0 &&
    (Number(repoCve.counts && repoCve.counts.total) || 0) === 0
  ) {
    return t("cve.badge_clean");
  }
  if (scanned === 0 && partial === 0) {
    return t("cve.badge_pending");
  }
  return t("cve.repo_badge_low");
}
