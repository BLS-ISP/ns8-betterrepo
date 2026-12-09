/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
import to from "await-to-js";
import { mapActions, mapState } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "./taskEvents";

export default {
  mixins: [TaskService, UtilService, TaskEventsMixin],
  computed: {
    ...mapState([
      "instanceName",
      "core",
      "overview",
      "overviewLoading",
      "overviewError",
      "overviewRequestSeq",
    ]),
  },
  methods: {
    ...mapActions([
      "setOverviewInStore",
      "setOverviewLoadingInStore",
      "setOverviewErrorInStore",
      "nextOverviewRequestSeq",
    ]),
    async loadOverview({ includeCatalog = true, forceRefresh = false } = {}) {
      if (!this.instanceName) {
        return null;
      }
      const seq = await this.nextOverviewRequestSeq();
      this.setOverviewLoadingInStore(true);
      this.setOverviewErrorInStore("");
      const taskAction = "get-overview";
      const eventId = this.getUuid();

      return new Promise((resolve) => {
        const isCurrent = () => this.$store.state.overviewRequestSeq === seq;

        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: (taskResult, taskContext) => {
            console.error(`${taskContext.action} aborted`, taskResult);
            if (isCurrent()) {
              this.setOverviewErrorInStore(this.$t("error.generic_error"));
              this.setOverviewLoadingInStore(false);
            }
            resolve(null);
          },
          completed: (taskContext, taskResult) => {
            const output = taskResult.output;
            if (isCurrent()) {
              this.setOverviewInStore(output);
              this.setOverviewLoadingInStore(false);
            }
            resolve(output);
          },
        });

        to(
          this.createModuleTaskForApp(this.instanceName, {
            action: taskAction,
            data: {
              include_catalog: Boolean(includeCatalog),
              force_refresh: Boolean(forceRefresh),
            },
            extra: {
              title: this.$t("action." + taskAction),
              isNotificationHidden: true,
              eventId,
            },
          })
        ).then(([err]) => {
          if (err) {
            cleanup();
            console.error(`error creating task ${taskAction}`, err);
            if (isCurrent()) {
              this.setOverviewErrorInStore(this.getErrorMessage(err));
              this.setOverviewLoadingInStore(false);
            }
            resolve(null);
          }
        });
      });
    },
  },
};
