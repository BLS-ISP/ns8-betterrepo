<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="default"
    :visible="isShown"
    :primary-button-disabled="!canUpdate || loading.update"
    :isLoading="loading.update"
    @modal-hidden="onHide"
    @primary-click="updateInstance"
  >
    <template slot="title">
      {{ $t("update.title", { instance: instanceLabel }) }}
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
          v-if="selectedVersionObj && selectedVersionObj.rootfull"
          kind="warning"
          :title="
            selectedVersionObj.subscription_rootfull_warning
              ? $t('install.rootfull_subscription_warning_title')
              : $t('install.rootfull_warning_title')
          "
          :description="
            selectedVersionObj.subscription_rootfull_warning
              ? $t('install.rootfull_subscription_warning_desc')
              : $t('install.rootfull_warning_desc')
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-if="error.update"
          kind="error"
          :title="$t('action.update-module')"
          :description="error.update"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <!-- Source repository picker when multiple enabled repos offer this image -->
        <div v-if="offers.length > 0" class="br-mb-05">
          <cv-select
            v-model="selectedRepo"
            :label="$t('update.repository_label')"
            :disabled="loading.update || offers.length <= 1"
          >
            <cv-select-option
              v-for="offer in offers"
              :key="offer.name"
              :value="offer.name"
            >
              {{ offer.name }} (P:{{ offer.priority }})
            </cv-select-option>
          </cv-select>
        </div>

        <!-- Target subversion selector -->
        <div class="br-mb-03">
          <cv-select
            v-model="selectedTag"
            :label="$t('update.target_version_label')"
            :disabled="loading.update || selectableVersions.length === 0"
          >
            <cv-select-option
              v-for="ver in selectableVersions"
              :key="ver.tag"
              :value="ver.tag"
            >
              {{ formatTargetLabel(ver) }}
            </cv-select-option>
          </cv-select>
        </div>

        <div v-if="hasTestingTargets" class="br-mb-03">
          <cv-checkbox
            v-model="includeTesting"
            value="includeTesting"
            :label="$t('update.include_testing')"
            :disabled="loading.update"
          />
        </div>

        <div v-if="hasOutOfTrackTargets" class="br-mb-05">
          <cv-checkbox
            v-model="includeOutOfTrack"
            value="includeOutOfTrack"
            :label="
              $t('update.include_out_of_track', {
                track: instance.version_track,
              })
            "
            :disabled="loading.update"
          />
        </div>

        <NsInlineNotification
          v-if="selectableVersions.length === 0"
          kind="info"
          :title="$t('update.no_targets_title')"
          :description="$t('update.no_targets_desc')"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <div v-if="shouldOfferPolicySync" class="br-mb-03">
          <cv-checkbox
            v-model="syncPolicy"
            value="syncPolicy"
            :label="policySyncLabel"
            :disabled="loading.update"
          />
        </div>
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.cancel") }}</template>
    <template slot="primary-button">{{ $t("update.confirm") }}</template>
  </NsModal>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";
import { trackForTargetVersion } from "@/utils/versionTrack";
import { formatCveShortLabel } from "@/utils/cveStatus";

export default {
  name: "UpdateSubversionModal",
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
  },
  data() {
    return {
      selectedRepo: "",
      selectedTag: "",
      includeTesting: false,
      includeOutOfTrack: false,
      syncPolicy: true,
      loading: {
        update: false,
      },
      error: {
        update: "",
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
    offers() {
      return (this.instance && this.instance.offers) || [];
    },
    currentOffer() {
      return (
        this.offers.find((o) => o.name === this.selectedRepo) ||
        this.offers[0] ||
        null
      );
    },
    allTargets() {
      if (!this.currentOffer) {
        return [];
      }
      return this.currentOffer.available_versions || [];
    },
    hasTestingTargets() {
      return this.allTargets.some((v) => Boolean(v.testing));
    },
    hasOutOfTrackTargets() {
      return Boolean(
        this.instance &&
          this.instance.version_track &&
          this.allTargets.some((v) => !v.in_track)
      );
    },
    selectableVersions() {
      return this.allTargets.filter((v) => {
        if (!this.includeTesting && v.testing) {
          return false;
        }
        if (!this.includeOutOfTrack && !v.in_track) {
          return false;
        }
        return true;
      });
    },
    selectedVersionObj() {
      return (
        this.selectableVersions.find((v) => v.tag === this.selectedTag) || null
      );
    },
    switchedRepo() {
      return Boolean(
        this.instance &&
          this.selectedRepo &&
          this.selectedRepo !== this.instance.effective_repository
      );
    },
    adjustedTrack() {
      if (
        !this.instance ||
        !this.instance.version_track ||
        !this.selectedVersionObj ||
        this.selectedVersionObj.in_track
      ) {
        return this.instance ? this.instance.version_track : "";
      }
      return trackForTargetVersion(
        this.instance.version_track,
        this.selectedVersionObj.tag
      );
    },
    shouldOfferPolicySync() {
      return Boolean(
        this.selectedVersionObj &&
          (this.switchedRepo ||
            (this.instance &&
              this.instance.version_track &&
              !this.selectedVersionObj.in_track))
      );
    },
    policySyncLabel() {
      if (
        this.switchedRepo &&
        this.selectedVersionObj &&
        !this.selectedVersionObj.in_track
      ) {
        return this.$t("update.sync_repo_and_track", {
          repo: this.selectedRepo,
          track: this.adjustedTrack || this.$t("policy.latest_short"),
        });
      }
      if (this.switchedRepo) {
        return this.$t("update.sync_repo", { repo: this.selectedRepo });
      }
      return this.$t("update.sync_track", {
        track: this.adjustedTrack || this.$t("policy.latest_short"),
      });
    },
    canUpdate() {
      return Boolean(this.instance && this.selectedTag);
    },
  },
  watch: {
    isShown(val) {
      if (val) {
        this.initForm();
      }
    },
    selectedRepo() {
      this.ensureValidTarget();
    },
    includeTesting() {
      this.ensureValidTarget();
    },
    includeOutOfTrack() {
      this.ensureValidTarget();
    },
  },
  methods: {
    initForm() {
      this.error.update = "";
      this.loading.update = false;
      this.syncPolicy = true;
      this.includeOutOfTrack = false;

      if (this.instance && this.instance.effective_repository) {
        this.selectedRepo = this.instance.effective_repository;
      } else if (this.offers.length > 0) {
        this.selectedRepo = this.offers[0].name;
      } else {
        this.selectedRepo = "";
      }

      const offer = this.currentOffer;
      this.includeTesting = Boolean(offer && offer.testing);
      this.ensureValidTarget();

      // If no in-track stable update exists, automatically expose out-of-track/testing choices
      if (this.selectableVersions.length === 0 && this.allTargets.length > 0) {
        this.includeOutOfTrack = true;
        if (this.selectableVersions.length === 0) {
          this.includeTesting = true;
        }
        this.ensureValidTarget();
      }
    },
    ensureValidTarget() {
      if (this.selectableVersions.some((v) => v.tag === this.selectedTag)) {
        return;
      }
      this.selectedTag =
        this.selectableVersions.length > 0
          ? this.selectableVersions[0].tag
          : "";
    },
    formatTargetLabel(ver) {
      const notes = [];
      if (ver.testing) {
        notes.push(this.$t("common.testing"));
      }
      if (!ver.in_track) {
        notes.push(this.$t("update.outside_track"));
      }
      if (ver.rootfull) {
        notes.push(this.$t("common.rootfull"));
      }
      if (ver.cve) {
        const cveTxt = formatCveShortLabel(ver.cve, (k, p) => this.$t(k, p));
        if (cveTxt) {
          notes.push(cveTxt);
        }
      }
      return notes.length > 0 ? `${ver.tag} (${notes.join(", ")})` : ver.tag;
    },
    async updateInstance() {
      if (!this.canUpdate) {
        return;
      }
      this.loading.update = true;
      this.error.update = "";
      const taskAction = "update-module";
      const eventId = this.getUuid();
      const moduleUrl = `${this.instance.source}:${this.selectedTag}`;

      const needPolicySave = this.shouldOfferPolicySync && this.syncPolicy;
      const newRepo = this.switchedRepo
        ? this.selectedRepo
        : this.instance.repository || "";
      const newTrack = this.adjustedTrack;

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.update = this.$t("error.generic_error");
          this.loading.update = false;
        },
        validationFailed: (validationErrors) => {
          this.loading.update = false;
          const first = (validationErrors || [])[0];
          this.error.update = first
            ? `${first.field}: ${first.error}`
            : this.$t("error.validation_error");
        },
        completed: async () => {
          if (needPolicySave) {
            await this.persistPolicy(this.instance.id, newRepo, newTrack);
          }
          this.loading.update = false;
          this.$emit("updated", {
            instanceId: this.instance.id,
            version: this.selectedTag,
          });
          this.$emit("hide");
        },
      });

      const [err] = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: {
            module_url: moduleUrl,
            instances: [this.instance.id],
          },
          extra: {
            title: this.$t("update.task_title", {
              instance: this.instance.id,
              version: this.selectedTag,
            }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.error.update = this.getErrorMessage(err);
        this.loading.update = false;
      }
    },
    persistPolicy(instanceId, repository, versionTrack) {
      return new Promise((resolve) => {
        const taskAction = "set-instance-policy";
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: () => resolve(),
          validationFailed: () => resolve(),
          completed: () => resolve(),
        });

        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            instance: instanceId,
            repository: repository || "",
            version_track: versionTrack || "",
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
      if (!this.loading.update) {
        this.$emit("hide");
      }
    },
  },
};
</script>
