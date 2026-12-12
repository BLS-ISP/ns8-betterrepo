//
// Copyright (C) 2026 GeneraBlack
// SPDX-License-Identifier: GPL-3.0-or-later
//
import Vue from "vue";
import App from "./App.vue";
import router from "./router";
import store from "./store";

import CarbonComponentsVue from "@carbon/vue";
Vue.use(CarbonComponentsVue);

import axios from "axios";
axios.defaults.timeout = 10000;
import VueAxios from "vue-axios";
Vue.use(VueAxios, axios);

import ns8Lib from "@nethserver/ns8-ui-lib";
Vue.use(ns8Lib);

import VueDateFns from "vue-date-fns";
Vue.use(VueDateFns);

import LottieAnimation from "lottie-web-vue";
Vue.use(LottieAnimation);

import vueDebounce from "vue-debounce";
Vue.use(vueDebounce);

// filters
import { Filters } from "@nethserver/ns8-ui-lib";
for (const f in Filters) {
  Vue.filter(f, Filters[f]);
}

Vue.config.productionTip = false;

// i18n (statically bundled so iframe boot can never 404 after module upgrades)
import VueI18n from "vue-i18n";
import { BUNDLED_LOCALES } from "./i18n";

Vue.use(VueI18n);

function detectPreferredLang() {
  try {
    const coreLocale =
      window.parent &&
      window.parent.core &&
      window.parent.core.$root &&
      window.parent.core.$root.$i18n &&
      window.parent.core.$root.$i18n.locale;
    const raw = String(coreLocale || navigator.language || "en")
      .substring(0, 2)
      .toLowerCase();
    return Object.prototype.hasOwnProperty.call(BUNDLED_LOCALES, raw)
      ? raw
      : "en";
  } catch {
    return "en";
  }
}

const i18n = new VueI18n({
  locale: detectPreferredLang(),
  fallbackLocale: "en",
  silentFallbackWarn: true,
  messages: BUNDLED_LOCALES,
});

// Auto-recover once with a cache-busting reload if a stale chunk is ever requested
function recoverFromChunkError(err) {
  const msg = String((err && err.message) || err || "");
  const name = String((err && err.name) || "");
  if (name === "ChunkLoadError" || /Loading chunk .* failed/i.test(msg)) {
    try {
      const key = "betterrepo_chunk_reload";
      if (!sessionStorage.getItem(key)) {
        sessionStorage.setItem(key, "1");
        const url = new URL(window.location.href);
        url.searchParams.set("_br", String(Date.now()));
        window.location.replace(url.toString());
      }
    } catch {
      window.location.reload();
    }
  }
}

router.onError(recoverFromChunkError);
window.addEventListener("unhandledrejection", (evt) => {
  if (evt && evt.reason) {
    recoverFromChunkError(evt.reason);
  }
});

new Vue({
  router,
  store,
  i18n,
  render: (h) => h(App),
}).$mount("#ns8-app");

try {
  sessionStorage.removeItem("br_reload_ts");
  sessionStorage.removeItem("betterrepo_chunk_reload");
} catch {
  // ignore restricted storage contexts
}
