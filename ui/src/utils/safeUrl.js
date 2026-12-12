/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

const UNSAFE_URL_CHARS = /[\s'"()<>]/;
// eslint-disable-next-line no-control-regex
const CONTROL_CHARS = /[\x00-\x1f\x7f]/;

/**
 * Validate external http(s) URLs strictly (rejects spaces and characters that
 * could break out of CSS or HTML link contexts).
 */
export function isSafeHttpUrl(value) {
  if (typeof value !== "string" || !value || UNSAFE_URL_CHARS.test(value)) {
    return false;
  }
  try {
    const parsed = new URL(value);
    return parsed.protocol === "https:" || parsed.protocol === "http:";
  } catch {
    return false;
  }
}

export function isSafeHttpsUrl(value) {
  if (!isSafeHttpUrl(value)) {
    return false;
  }
  try {
    return new URL(value).protocol === "https:";
  } catch {
    return false;
  }
}

/**
 * Validate and safely percent-encode an external http(s) asset URL (e.g. logos
 * or screenshots whose filenames contain spaces or parentheses like "Image 1.png").
 */
export function sanitizeHttpUrl(value) {
  if (typeof value !== "string") {
    return "";
  }
  const trimmed = value.trim();
  if (!trimmed || CONTROL_CHARS.test(trimmed)) {
    return "";
  }
  try {
    const parsed = new URL(trimmed);
    if (parsed.protocol !== "https:" && parsed.protocol !== "http:") {
      return "";
    }
    const safeHref = parsed.href
      .replace(/\(/g, "%28")
      .replace(/\)/g, "%29")
      .replace(/'/g, "%27")
      .replace(/"/g, "%22");
    return isSafeHttpUrl(safeHref) ? safeHref : "";
  } catch {
    return "";
  }
}

function screenshotBasename(url) {
  try {
    const path = decodeURIComponent(new URL(url).pathname);
    return (path.split("/").pop() || "").toLowerCase();
  } catch {
    return String(url || "").toLowerCase();
  }
}

/**
 * Sanitize, deduplicate, and naturally sort screenshot URLs by filename
 * (e.g. screen1, screen2, ..., screen10; 01-discover, 02-installed, ...).
 */
export function normalizeScreenshots(urls) {
  if (!Array.isArray(urls)) {
    return [];
  }
  const seen = new Set();
  const out = [];
  for (const raw of urls) {
    const safe = sanitizeHttpUrl(raw);
    if (safe && !seen.has(safe)) {
      seen.add(safe);
      out.push(safe);
    }
  }
  out.sort((a, b) =>
    screenshotBasename(a).localeCompare(screenshotBasename(b), undefined, {
      numeric: true,
      sensitivity: "base",
    })
  );
  return out;
}
