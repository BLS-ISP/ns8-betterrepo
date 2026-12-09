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
    @primary-click="addRepository"
  >
    <template slot="title">
      {{ $t("consent.title", { forge: forge ? forge.name : "" }) }}
    </template>
    <template slot="content">
      <div v-if="forge">
        <NsInlineNotification
          kind="info"
          :title="$t('consent.notice_title')"
          :description="
            $t('consent.notice_desc', {
              forge: forge.name,
              url: forge.url,
            })
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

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
            v-model.trim="repoName"
            :label="$t('repositories.name_label')"
            :invalid-message="error.name"
            :disabled="loading.add"
            ref="repoName"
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
            v-model="enableTesting"
            value="enableTesting"
            :label="$t('repositories.testing_label')"
            :disabled="loading.add"
          />
        </div>
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.cancel") }}</template>
    <template slot="primary-button">{{ $t("consent.confirm") }}</template>
  </NsModal>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";

export default {
  name: "ConsentAddRepoModal",
  mixins: [TaskService, UtilService, TaskEventsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    forge: {
      type: Object,
      default: null,
    },
    testingDefault: {
      type: Boolean,
      default: false,
    },
  },
  data() {
    return {
      repoName: "",
      priority: "50",
      enableTesting: false,
      loading: {
        add: false,
      },
      error: {
        add: "",
        name: "",
        priority: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core"]),
  },
  watch: {
    isShown(val) {
      if (val && this.forge) {
        this.repoName = this.forge.suggested_repo_name || this.forge.id || "";
        this.priority = String(
          typeof this.forge.suggested_priority === "number"
            ? this.forge.suggested_priority
            : 50
        );
        this.enableTesting = Boolean(this.testingDefault);
        this.error.add = "";
        this.error.name = "";
        this.error.priority = "";
        this.loading.add = false;
      }
    },
  },
  methods: {
    validate() {
      this.error.name = "";
      this.error.priority = "";
      this.error.add = "";
      if (
        !this.repoName ||
        !/^[a-zA-Z0-9][a-zA-Z0-9_-]*$/.test(this.repoName)
      ) {
        this.error.name = this.$t("repositories.invalid_name");
        this.focusElement("repoName");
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
    async addRepository() {
      if (!this.forge || !this.validate()) {
        return;
      }
      this.loading.add = true;
      const prio = parseInt(this.priority, 10);
      const urls = [this.forge.url];
      if (this.forge.alt_url && this.forge.alt_url !== this.forge.url) {
        urls.push(this.forge.alt_url);
      }

      let lastError = "";
      let succeededUrl = "";
      for (const candidateUrl of urls) {
        const res = await this.tryAddRepoUrl(candidateUrl);
        if (res.ok) {
          succeededUrl = candidateUrl;
          break;
        }
        lastError = res.error;
        if (res.validationField === "name") {
          break;
        }
      }

      if (!succeededUrl) {
        this.loading.add = false;
        this.error.add = lastError || this.$t("error.generic_error");
        return;
      }

      await this.savePriority(this.repoName, prio);
      this.loading.add = false;
      this.$emit("added", {
        name: this.repoName,
        url: succeededUrl,
        priority: prio,
        testing: this.enableTesting,
      });
      this.$emit("hide");
    },
    tryAddRepoUrl(url) {
      return new Promise((resolve) => {
        const taskAction = "add-repository";
        const eventId = this.getUuid();

        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: (taskResult) => {
            resolve({
              ok: false,
              error:
                (taskResult && taskResult.error) ||
                this.$t("error.generic_error"),
            });
          },
          validationFailed: (validationErrors) => {
            const first = (validationErrors || [])[0];
            if (first && first.field === "name") {
              this.error.name = this.$t("repositories.name_exists");
              resolve({
                ok: false,
                validationField: "name",
                error: this.$t("repositories.name_exists"),
              });
            } else {
              resolve({
                ok: false,
                error: first
                  ? `${first.field}: ${first.error}`
                  : this.$t("error.validation_error"),
              });
            }
          },
          completed: () => {
            resolve({ ok: true });
          },
        });

        to(
          this.createClusterTaskForApp({
            action: taskAction,
            data: {
              name: this.repoName,
              url,
              status: true,
              testing: Boolean(this.enableTesting),
            },
            extra: {
              title: this.$t("repositories.add_task_title", {
                name: this.repoName,
              }),
              description: this.$t("common.processing"),
              eventId,
            },
          })
        ).then(([err]) => {
          if (err) {
            cleanup();
            resolve({ ok: false, error: this.getErrorMessage(err) });
          }
        });
      });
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
