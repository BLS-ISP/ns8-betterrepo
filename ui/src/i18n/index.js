//
// Copyright (C) 2026 GeneraBlack
// SPDX-License-Identifier: GPL-3.0-or-later
//
import enTranslation from "../../public/i18n/en/translation.json";
import deTranslation from "../../public/i18n/de/translation.json";

export const BUNDLED_LOCALES = {
  en: enTranslation,
  de: deTranslation,
};

/**
 * Resolve bundled translations synchronously without async webpack chunks so
 * cached iframe HTML can never fail with 404 ChunkLoadError after a module update.
 */
export function getLanguageMessages(lang) {
  const key = String(lang || "en")
    .substring(0, 2)
    .toLowerCase();
  return BUNDLED_LOCALES[key] || BUNDLED_LOCALES.en;
}

export async function loadLanguage(lang) {
  return { default: getLanguageMessages(lang) };
}
