<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="default"
    :visible="isShown"
    :primary-button-disabled="loading.save"
    :isLoading="loading.save"
    @modal-hidden="onHide"
    @primary-click="saveRepository"
  >
    <template slot="title">
      {{ $t("repositories.edit_modal_title", { name: repo ? repo.name : "" }) }}
    </template>
    <template slot="content">
      <div v-if="repo">
        <div class="br-mb-05 br-muted br-mono br-break-word">
          {{ repo.url }}
        </div>

        <NsInlineNotification
          v-if="error.save"
          kind="error"
          :title="$t('action.alter-repository')"
          :description="error.save"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <div class="br-mb-05">
          <NsTextInput
            v-model="priority"
            type="number"
            min="0"
            max="1000"
            :label="$t('repositories.priority_label')"
            :helper-text="
              $t('repositories.priority_default_hint', {
                defaultPriority: repo.default_priority,
              })
            "
            :invalid-message="error.priority"
            :disabled="loading.save"
            ref="priority"
          />
          <NsButton
            v-if="Number(priority) !== Number(repo.default_priority)"
            kind="ghost"
            size="small"
            type="button"
            :icon="Reset20"
            @click="priority = String(repo.default_priority)"
            :disabled="loading.save"
          >
            {{ $t("repositories.reset_priority") }}
          </NsButton>
        </div>

        <div class="br-mb-03">
          <cv-checkbox
            v-model="status"
            value="status"
            :label="$t('repositories.enabled_label')"
            :disabled="loading.save || isProtectedRepo"
          />
        </div>

        <div class="br-mb-03">
          <cv-checkbox
            v-model="testing"
            value="testing"
            :label="$t('repositories.testing_label')"
            :disabled="loading.save"
          />
        </div>
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.cancel") }}</template>
    <template slot="primary-button">{{ $t("common.save") }}</template>
  </NsModal>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import Reset20 from "@carbon/icons-vue/es/reset/20";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";

export default {
  name: "EditRepositoryModal",
  mixins: [TaskService, UtilService, TaskEventsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    repo: {
      type: Object,
      default: null,
    },
  },
  data() {
    return {
      Reset20,
      status: true,
      testing: false,
      priority: "50",
      loading: {
        save: false,
      },
      error: {
        save: "",
        priority: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core"]),
    isProtectedRepo() {
      return Boolean(
        this.repo &&
          (this.repo.name === "default" || this.repo.name === "subscription")
      );
    },
  },
  watch: {
    isShown(val) {
      if (val && this.repo) {
        this.status = Boolean(this.repo.status);
        this.testing = Boolean(this.repo.testing);
        this.priority = String(this.repo.priority);
        this.error.save = "";
        this.error.priority = "";
        this.loading.save = false;
      }
    },
  },
  methods: {
    async saveRepository() {
      if (!this.repo) {
        return;
      }
      this.error.save = "";
      this.error.priority = "";
      const prio = parseInt(this.priority, 10);
      if (isNaN(prio) || prio < 0 || prio > 1000) {
        this.error.priority = this.$t("repositories.invalid_priority");
        this.focusElement("priority");
        return;
      }

      this.loading.save = true;
      const clusterChanged =
        Boolean(this.status) !== Boolean(this.repo.status) ||
        Boolean(this.testing) !== Boolean(this.repo.testing);

      if (clusterChanged) {
        const res = await this.alterClusterRepo();
        if (!res.ok) {
          this.error.save = res.error;
          this.loading.save = false;
          return;
        }
      }

      const resetToDefault = prio === Number(this.repo.default_priority);
      const prioRes = await this.saveRepoPriority(
        this.repo.name,
        resetToDefault ? null : prio
      );
      if (!prioRes.ok) {
        this.error.save = prioRes.error;
        this.loading.save = false;
        return;
      }

      this.loading.save = false;
      if (!clusterChanged) {
        this.createNotificationForApp({
          title: this.$t("repositories.updated_title"),
          description: this.$t("repositories.updated_desc", {
            name: this.repo.name,
          }),
          type: "success",
        });
      }
      this.$emit("saved");
      this.$emit("hide");
    },
    alterClusterRepo() {
      return new Promise((resolve) => {
        const taskAction = "alter-repository";
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: () =>
            resolve({ ok: false, error: this.$t("error.generic_error") }),
          validationFailed: (validationErrors) => {
            const first = (validationErrors || [])[0];
            resolve({
              ok: false,
              error: first
                ? `${first.field}: ${first.error}`
                : this.$t("error.validation_error"),
            });
          },
          completed: () => resolve({ ok: true }),
        });

        to(
          this.createClusterTaskForApp({
            action: taskAction,
            data: {
              name: this.repo.name,
              status: Boolean(this.status),
              testing: Boolean(this.testing),
            },
            extra: {
              title: this.$t("repositories.edit_task_title", {
                name: this.repo.name,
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
    saveRepoPriority(repoName, priorityValue) {
      return new Promise((resolve) => {
        const taskAction = "set-repo-priority";
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: () =>
            resolve({ ok: false, error: this.$t("error.generic_error") }),
          validationFailed: (validationErrors) => {
            const first = (validationErrors || [])[0];
            resolve({
              ok: false,
              error: first
                ? `${first.field}: ${first.error}`
                : this.$t("error.validation_error"),
            });
          },
          completed: () => resolve({ ok: true }),
        });

        to(
          this.createModuleTaskForApp(this.instanceName, {
            action: taskAction,
            data: {
              name: repoName,
              priority: priorityValue,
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
            resolve({ ok: false, error: this.getErrorMessage(err) });
          }
        });
      });
    },
    onHide() {
      if (!this.loading.save) {
        this.$emit("hide");
      }
    },
  },
};
</script>
