//
// Copyright (C) 2026 GeneraBlack
// SPDX-License-Identifier: GPL-3.0-or-later
//
import Vue from "vue";
import VueRouter from "vue-router";
import Discover from "../views/Discover.vue";
import InstalledApps from "../views/InstalledApps.vue";
import Repositories from "../views/Repositories.vue";
import Settings from "../views/Settings.vue";
import Status from "../views/Status.vue";

Vue.use(VueRouter);

const routes = [
  {
    path: "/",
    name: "Discover",
    component: Discover,
    alias: "/discover",
  },
  {
    path: "/installed",
    name: "InstalledApps",
    component: InstalledApps,
  },
  {
    path: "/repositories",
    name: "Repositories",
    component: Repositories,
  },
  {
    path: "/settings",
    name: "Settings",
    component: Settings,
  },
  {
    path: "/status",
    name: "Status",
    component: Status,
  },
  {
    path: "/about",
    name: "About",
    component: () =>
      import(/* webpackChunkName: "about" */ "../views/About.vue"),
  },
];

const router = new VueRouter({
  base: process.env.BASE_URL,
  routes,
});

export default router;
