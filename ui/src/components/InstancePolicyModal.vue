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
    @primary-click="savePolicy"
  >
    <template slot="title">
      {{ $t("policy.title", { instance: instanceLabel }) }}
    </template>
    <template slot="content">
      <div v-if="instance">
        <div class="br-mb-05">
          <div class="br-muted br-mono">{{ instance.source }}</div>
          <div class="br-mt-04">
            {{ $t("update.current_version") }}:
            <strong class="br-mono">{{ instance.version }}</strong>
          </div>
        </div>

        <NsInlineNotification
          v-if="instance.repository_missing"
          kind="warning"
          :title="$t('installed.pinned_repo_missing_title')"
          :description="
            $t('installed.pinned_repo_missing_desc', {
              repo: instance.repository,
            })
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-if="error.save"
          kind="error"
          :title="$t('action.set-instance-policy')"
          :description="error.save"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <div class="br-mb-05">
          <cv-select
            v-model="selectedRepo"
            :label="$t('policy.repository_label')"
            :disabled="loading.save"
          >
            <cv-select-option value="">
              {{ $t("policy.repository_auto") }}
            </cv-select-option>
            <cv-select-option
              v-for="repo in selectableRepos"
              :key="repo.name"
              :value="repo.name"
            >
              {{ formatRepoOption(repo) }}
            </cv-select-option>
          </cv-select>
        </div>

        <div class="br-mb-05">
          <cv-select
            v-model="trackMode"
            :label="$t('policy.version_track_label')"
            :disabled="loading.save"
          >
            <cv-select-option value="latest">
              {{ $t("policy.track_latest") }}
            </cv-select-option>
            <cv-select-option v-if="parsedCurrent" value="major">
              {{
                $t("policy.track_major", {
                  track: parsedCurrent.major + ".x",
                })
              }}
            </cv-select-option>
            <cv-select-option v-if="parsedCurrent" value="minor">
              {{
                $t("policy.track_minor", {
                  track: parsedCurrent.major + "." + parsedCurrent.minor + ".x",
                })
              }}
            </cv-select-option>
            <cv-select-option v-if="parsedCurrent" value="pin">
              {{
                $t("policy.track_pin", {
                  version: instance.version,
                })
              }}
            </cv-select-option>
            <cv-select-option value="custom">
              {{ $t("policy.track_custom") }}
            </cv-select-option>
          </cv-select>
        </div>

        <div v-if="trackMode === 'custom'" class="br-mb-05">
          <NsTextInput
            v-model.trim="customTrack"
            :label="$t('policy.custom_track_label')"
            placeholder="1.x, 1.2.x, =1.2.3"
            :helper-text="$t('policy.custom_track_helper')"
            :invalid-message="error.version_track"
            :disabled="loading.save"
            ref="customTrack"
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
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";
import {
  buildTrackFromMode,
  inferModeFromTrack,
  isValidVersionTrack,
  parseSemverTag,
} from "@/utils/versionTrack";

export default {
  name: "InstancePolicyModal",
  mixins: [TaskService, UtilService, TaskEventsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    instance: {
      type: Object,
      default: null,
    },
    repositories: {
      type: Array,
      default: () => [],
    },
  },
  data() {
    return {
      selectedRepo: "",
      trackMode: "latest",
      customTrack: "",
      loading: {
        save: false,
      },
      error: {
        save: "",
        version_track: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core"]),
    instanceLabel() {
      if (!this.instance) {
        return "";
      }
      return this.instance.ui_name
        ? `${this.instance.ui_name} (${this.instance.id})`
        : this.instance.id;
    },
    parsedCurrent() {
      return this.instance ? parseSemverTag(this.instance.version) : null;
    },
    offerNameSet() {
      const names = new Set();
      for (const offer of (this.instance && this.instance.offers) || []) {
        names.add(offer.name);
      }
      return names;
    },
    selectableRepos() {
      // Show repositories offering this source first, followed by other configured repos
      const repos = Array.isArray(this.repositories) ? this.repositories : [];
      const matching = repos.filter((r) => this.offerNameSet.has(r.name));
      const others = repos.filter((r) => !this.offerNameSet.has(r.name));
      return [...matching, ...others];
    },
  },
  watch: {
    isShown(val) {
      if (val) {
        this.initForm();
      }
    },
  },
  methods: {
    initForm() {
      this.error.save = "";
      this.error.version_track = "";
      this.loading.save = false;
      if (!this.instance) {
        return;
      }
      const existingRepo = this.instance.repository || "";
      const repoExists = this.selectableRepos.some(
        (r) => r.name === existingRepo
      );
      this.selectedRepo = repoExists ? existingRepo : "";
      this.trackMode = inferModeFromTrack(
        this.instance.version_track,
        this.instance.version
      );
      this.customTrack =
        this.trackMode === "custom" ? this.instance.version_track || "" : "";
    },
    formatRepoOption(repo) {
      const tags = [`P:${repo.priority}`];
      if (this.offerNameSet.has(repo.name)) {
        tags.push(this.$t("policy.offers_app"));
      }
      if (!repo.status) {
        tags.push(this.$t("common.disabled"));
      }
      return `${repo.name} (${tags.join(", ")})`;
    },
    computeEffectiveTrack() {
      if (this.trackMode === "custom") {
        return (this.customTrack || "").trim();
      }
      return buildTrackFromMode(
        this.trackMode,
        this.instance ? this.instance.version : ""
      );
    },
    async savePolicy() {
      this.error.save = "";
      this.error.version_track = "";
      const track = this.computeEffectiveTrack();
      if (!isValidVersionTrack(track)) {
        this.error.version_track = this.$t("policy.invalid_version_track");
        this.focusElement("customTrack");
        return;
      }

      this.loading.save = true;
      const taskAction = "set-instance-policy";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.save = this.$t("error.generic_error");
          this.loading.save = false;
        },
        validationFailed: (validationErrors) => {
          this.loading.save = false;
          for (const ve of validationErrors || []) {
            if (ve.field === "version_track") {
              this.error.version_track = this.$t("policy." + ve.error);
            } else {
              this.error.save = `${ve.field}: ${ve.error}`;
            }
          }
        },
        completed: () => {
          this.loading.save = false;
          this.createNotificationForApp({
            title: this.$t("policy.saved_title"),
            description: this.$t("policy.saved_description", {
              instance: this.instance.id,
            }),
            type: "success",
          });
          this.$emit("saved");
          this.$emit("hide");
        },
      });

      const [err] = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            instance: this.instance.id,
            repository: this.selectedRepo || "",
            version_track: track,
          },
          extra: {
            title: this.$t("action." + taskAction),
            isNotificationHidden: true,
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.error.save = this.getErrorMessage(err);
        this.loading.save = false;
      }
    },
    onHide() {
      if (!this.loading.save) {
        this.$emit("hide");
      }
    },
  },
};
</script>
