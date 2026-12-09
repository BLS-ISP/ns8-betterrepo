//
// Copyright (C) 2026 GeneraBlack
// SPDX-License-Identifier: GPL-3.0-or-later
//
export async function loadLanguage(lang) {
  try {
    const messages = await import(
      /* webpackChunkName: "lang-[request]" */ `../../public/i18n/${lang}/translation.json`
    );
    return messages;
  } catch (error) {
    console.warn(
      `Cannot import ${lang} language messages, falling back to English.`,
      error
    );

    if (lang !== "en") {
      return loadLanguage("en");
    }
  }
}
