/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

const UNSAFE_URL_CHARS = /[\s'"()<>]/;

/**
 * Validate external http(s) URLs and reject characters that could break out of
 * CSS or HTML link contexts.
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
