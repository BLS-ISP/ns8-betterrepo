/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
import { QueryParamService } from "@nethserver/ns8-ui-lib";

export const DEFAULT_PAGE = "discover";
export const VALID_PAGES = [
  "discover",
  "installed",
  "repositories",
  "settings",
  "status",
  "about",
];

export function normalizePage(rawPage) {
  const candidate = String(rawPage || "").trim();
  return VALID_PAGES.includes(candidate) ? candidate : DEFAULT_PAGE;
}

/**
 * Overrides @nethserver/ns8-ui-lib's QueryParamService default page ("status")
 * with BetterRepo's landing page ("discover") so opening #/apps/<instance>
 * from the App Drawer starts URL polling and highlights the active sidebar item.
 */
export default {
  mixins: [QueryParamService],
  methods: {
    getPage() {
      const queryParams = this.getQueryParamsForApp();
      return normalizePage(queryParams.page);
    },
    initUrlBindingForApp(context, page) {
      const requestedPage = this.getPage();
      if (requestedPage !== page) {
        return null;
      }
      this.syncQueryParamsAndDataForApp(context);
      return setInterval(() => this.checkUrlChangeForApp(context, page), 500);
    },
    checkUrlChangeForApp(context, page) {
      const newUrl = window.parent.location.href;
      if (newUrl !== context.currentUrl) {
        context.currentUrl = newUrl;
        const requestedPage = this.getPage();
        const match = /#\/apps\/([a-zA-Z0-9_-]+)/.exec(
          window.parent.location.hash
        );
        const appInstance = match ? match[1] : this.instanceName;
        context.$root.$emit("appNavigation", appInstance, requestedPage);
        if (requestedPage !== page) {
          window.dispatchEvent(
            new CustomEvent("changeRoute", {
              detail: requestedPage,
            })
          );
        } else {
          this.syncQueryParamsAndDataForApp(context);
        }
      }
      context.currentUrl = window.parent.location.href;
    },
  },
};
