<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="default"
    :visible="isShown"
    :primary-button-disabled="loading.add"
    :isLoading="loading.add"
    @modal-hidden="onHide"
    @primary-click="createRepository"
  >
    <template slot="title">{{ $t("repositories.add_modal_title") }}</template>
    <template slot="content">
      <NsInlineNotification
        v-if="error.add"
        kind="error"
        :title="$t('action.add-repository')"
        :description="error.add"
        :showCloseButton="false"
        class="br-mb-05"
      />
      <div class="br-mb-05">
        <NsTextInput
          v-model.trim="name"
          :label="$t('repositories.name_label')"
          placeholder="my-community-repo"
          :invalid-message="error.name"
          :disabled="loading.add"
          ref="name"
        />
      </div>
      <div class="br-mb-05">
        <NsTextInput
          v-model.trim="url"
          :label="$t('repositories.url_label')"
          placeholder="https://example.org/ns8-repo/"
          :invalid-message="error.url"
          :disabled="loading.add"
          ref="url"
        />
      </div>
      <div class="br-mb-05">
        <NsTextInput
          v-model="priority"
          type="number"
          min="0"
          max="1000"
          :label="$t('repositories.priority_label')"
          :helper-text="$t('repositories.priority_helper')"
          :invalid-message="error.priority"
          :disabled="loading.add"
          ref="priority"
        />
      </div>
      <div class="br-mb-03">
        <cv-checkbox
          v-model="status"
          value="status"
          :label="$t('repositories.enabled_label')"
          :disabled="loading.add"
        />
      </div>
      <div class="br-mb-03">
        <cv-checkbox
          v-model="testing"
          value="testing"
          :label="$t('repositories.testing_label')"
          :disabled="loading.add"
        />
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.cancel") }}</template>
    <template slot="primary-button">{{
      $t("repositories.add_confirm")
    }}</template>
  </NsModal>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";
import { isSafeHttpUrl } from "@/utils/safeUrl";

export default {
  name: "AddRepositoryModal",
  mixins: [TaskService, UtilService, TaskEventsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
  },
  data() {
    return {
      name: "",
      url: "",
      priority: "50",
      status: true,
      testing: false,
      loading: {
        add: false,
      },
      error: {
        add: "",
        name: "",
        url: "",
        priority: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core"]),
  },
  watch: {
    isShown(val) {
      if (val) {
        this.name = "";
        this.url = "";
        this.priority = "50";
        this.status = true;
        this.testing = false;
        this.error.add = "";
        this.error.name = "";
        this.error.url = "";
        this.error.priority = "";
        this.loading.add = false;
      }
    },
  },
  methods: {
    validate() {
      this.error.add = "";
      this.error.name = "";
      this.error.url = "";
      this.error.priority = "";
      if (!this.name || !/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(this.name)) {
        this.error.name = this.$t("repositories.invalid_name");
        this.focusElement("name");
        return false;
      }
      if (!isSafeHttpUrl(this.url)) {
        this.error.url = this.$t("repositories.invalid_url");
        this.focusElement("url");
        return false;
      }
      const prio = parseInt(this.priority, 10);
      if (isNaN(prio) || prio < 0 || prio > 1000) {
        this.error.priority = this.$t("repositories.invalid_priority");
        this.focusElement("priority");
        return false;
      }
      return true;
    },
    async createRepository() {
      if (!this.validate()) {
        return;
      }
      this.loading.add = true;
      const prio = parseInt(this.priority, 10);
      const normalizedUrl = this.url.replace(/\/+$/, "") + "/";
      const taskAction = "add-repository";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.add = this.$t("error.generic_error");
          this.loading.add = false;
        },
        validationFailed: (validationErrors) => {
          this.loading.add = false;
          for (const ve of validationErrors || []) {
            if (ve.field === "name") {
              this.error.name = this.$t("repositories.name_exists");
            } else if (ve.field === "url") {
              const errKey = `repositories.url_errors.${ve.error}`;
              this.error.url = this.$te(errKey)
                ? this.$t(errKey)
                : this.$t("repositories.invalid_url");
            } else {
              this.error.add = `${ve.field}: ${ve.error}`;
            }
          }
        },
        completed: async () => {
          await this.savePriority(this.name, prio);
          this.loading.add = false;
          this.$emit("added");
          this.$emit("hide");
        },
      });

      const [err] = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: {
            name: this.name,
            url: normalizedUrl,
            status: Boolean(this.status),
            testing: Boolean(this.testing),
          },
          extra: {
            title: this.$t("repositories.add_task_title", { name: this.name }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.error.add = this.getErrorMessage(err);
        this.loading.add = false;
      }
    },
    savePriority(repoName, prio) {
      return new Promise((resolve) => {
        const taskAction = "set-repo-priority";
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: () => resolve(),
          validationFailed: () => resolve(),
          completed: () => resolve(),
        });
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            name: repoName,
            priority: prio,
          },
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        }).catch(() => {
          cleanup();
          resolve();
        });
      });
    },
    onHide() {
      if (!this.loading.add) {
        this.$emit("hide");
      }
    },
  },
};
</script>
