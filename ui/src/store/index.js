//
// Copyright (C) 2026 GeneraBlack
// SPDX-License-Identifier: GPL-3.0-or-later
//
import Vue from "vue";
import Vuex from "vuex";

Vue.use(Vuex);

export default new Vuex.Store({
  state: {
    appName: "",
    instanceName: "",
    instanceLabel: "",
    core: null,
    overview: null,
    overviewLoading: false,
    overviewError: "",
    overviewRequestSeq: 0,
  },
  getters: {
    updatesAvailableCount(state) {
      if (!state.overview || !Array.isArray(state.overview.installed_apps)) {
        return 0;
      }
      return state.overview.installed_apps.filter((app) => Boolean(app.update))
        .length;
    },
    missingPinnedReposCount(state) {
      if (!state.overview || !Array.isArray(state.overview.installed_apps)) {
        return 0;
      }
      return state.overview.installed_apps.filter((app) =>
        Boolean(app.repository_missing)
      ).length;
    },
  },
  mutations: {
    setInstanceName(state, instanceName) {
      state.instanceName = instanceName;
    },
    setInstanceLabel(state, instanceLabel) {
      state.instanceLabel = instanceLabel;
    },
    setCore(state, core) {
      state.core = core;
    },
    setAppName(state, appName) {
      state.appName = appName;
    },
    setOverview(state, overview) {
      state.overview = overview;
    },
    setOverviewLoading(state, loading) {
      state.overviewLoading = loading;
    },
    setOverviewError(state, error) {
      state.overviewError = error;
    },
    incrementOverviewRequestSeq(state) {
      state.overviewRequestSeq += 1;
    },
  },
  actions: {
    setInstanceNameInStore(context, instanceName) {
      context.commit("setInstanceName", instanceName);
    },
    setInstanceLabelInStore(context, instanceLabel) {
      context.commit("setInstanceLabel", instanceLabel);
    },
    setCoreInStore(context, core) {
      context.commit("setCore", core);
    },
    setAppNameInStore(context, appName) {
      context.commit("setAppName", appName);
    },
    setOverviewInStore(context, overview) {
      context.commit("setOverview", overview);
    },
    setOverviewLoadingInStore(context, loading) {
      context.commit("setOverviewLoading", loading);
    },
    setOverviewErrorInStore(context, error) {
      context.commit("setOverviewError", error);
    },
    nextOverviewRequestSeq(context) {
      context.commit("incrementOverviewRequestSeq");
      return context.state.overviewRequestSeq;
    },
  },
  modules: {},
});
