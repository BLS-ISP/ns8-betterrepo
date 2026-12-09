<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <div id="ns8-app">
    <cv-content id="main-content" class="app-content">
      <AppSideMenu />
      <AppMobileSideMenu />
      <router-view />
    </cv-content>
  </div>
</template>

<script>
import AppSideMenu from "./components/AppSideMenu";
import AppMobileSideMenu from "./components/AppMobileSideMenu";
import { mapState, mapActions } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import to from "await-to-js";
import AppRoutingMixin, {
  DEFAULT_PAGE,
  normalizePage,
} from "./mixins/appRouting";
import TaskEventsMixin from "./mixins/taskEvents";

export default {
  name: "App",
  components: { AppSideMenu, AppMobileSideMenu },
  mixins: [AppRoutingMixin, TaskService, UtilService, TaskEventsMixin],
  computed: {
    ...mapState(["instanceName", "instanceLabel", "core"]),
  },
  created() {
    const core = window.parent.core;
    this.setCoreInStore(core);
    const match = /#\/apps\/([a-zA-Z0-9_-]+)/.exec(window.parent.location.hash);
    const instanceName = match ? match[1] : "betterrepo1";
    this.setInstanceNameInStore(instanceName);
    this.getInstanceLabel();
    this.setAppName();

    this._onChangeRoute = (e) => {
      const requestedPage = normalizePage(e.detail);
      const targetPath = `/${requestedPage}`;
      if (this.$route.path !== targetPath) {
        this.$router.replace(targetPath);
      }
    };
    window.addEventListener("changeRoute", this._onChangeRoute, false);

    if (core && core.$root) {
      core.$root.$emit("configureKeyboardShortcuts", window);
    }

    const queryParams = this.getQueryParamsForApp();
    const requestedPage = normalizePage(queryParams.page);

    if (requestedPage !== DEFAULT_PAGE) {
      this.$router.replace(`/${requestedPage}`);
    }
  },
  beforeDestroy() {
    if (this._onChangeRoute) {
      window.removeEventListener("changeRoute", this._onChangeRoute, false);
    }
  },
  methods: {
    ...mapActions([
      "setInstanceNameInStore",
      "setInstanceLabelInStore",
      "setCoreInStore",
      "setAppNameInStore",
    ]),
    async getInstanceLabel() {
      const taskAction = "get-name";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
        },
        completed: (taskContext, taskResult) => {
          this.setInstanceLabelInStore(taskResult.output.name);
        },
      });

      const [err] = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        console.error(`error creating task ${taskAction}`, err);
        this.createErrorNotificationForApp(
          err,
          this.$t("task.cannot_create_task", { action: taskAction })
        );
      }
    },
    setAppName() {
      const metadata = require("../public/metadata.json");
      this.setAppNameInStore(metadata.name);
    },
  },
};
</script>

<style lang="scss">
@import "styles/carbon-utils";
@import "styles/betterrepo";
</style>
