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

// i18n
import VueI18n from "vue-i18n";
import { loadLanguage } from "./i18n";

loadI18n();

async function loadI18n() {
  const coreLocale =
    window.parent &&
    window.parent.core &&
    window.parent.core.$root &&
    window.parent.core.$root.$i18n &&
    window.parent.core.$root.$i18n.locale;
  const preferredLang = String(coreLocale || navigator.language || "en")
    .substring(0, 2)
    .toLowerCase();
  const enMessages = await loadLanguage("en");
  Vue.use(VueI18n);
  const i18n = new VueI18n({
    locale: "en",
    fallbackLocale: "en",
    silentFallbackWarn: true,
    messages: {
      en: enMessages.default,
    },
  });

  if (preferredLang && preferredLang !== "en") {
    const localMessages = await loadLanguage(preferredLang);
    if (localMessages && localMessages.default) {
      i18n.setLocaleMessage(preferredLang, localMessages.default);
      i18n.locale = preferredLang;
    }
  }

  new Vue({
    router,
    store,
    i18n,
    render: (h) => h(App),
  }).$mount("#ns8-app");
}
