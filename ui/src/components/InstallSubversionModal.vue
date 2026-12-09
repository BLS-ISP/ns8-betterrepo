<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="default"
    :visible="isShown"
    :primary-button-disabled="!canInstall || loading.install"
    :isLoading="loading.install"
    @modal-hidden="onHide"
    @primary-click="installModule"
  >
    <template slot="title">
      {{ $t("install.title", { name: displayName }) }}
    </template>
    <template slot="content">
      <div v-if="app">
        <div class="br-mb-05">
          <div class="br-muted br-mono">{{ app.source }}</div>
        </div>

        <NsInlineNotification
          v-if="showRootfullWarning"
          kind="warning"
          :title="
            subscriptionIsActive
              ? $t('install.rootfull_subscription_warning_title')
              : $t('install.rootfull_warning_title')
          "
          :description="
            subscriptionIsActive
              ? $t('install.rootfull_subscription_warning_desc')
              : $t('install.rootfull_warning_desc')
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-if="error.install"
          kind="error"
          :title="$t('action.add-module')"
          :description="error.install"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <!-- Repository selector -->
        <div v-if="offers.length > 0" class="br-mb-05">
          <cv-select
            v-model="selectedRepo"
            :label="$t('install.repository_label')"
            :disabled="loading.install || offers.length <= 1"
          >
            <cv-select-option
              v-for="offer in offers"
              :key="offer.name"
              :value="offer.name"
            >
              {{ formatOfferLabel(offer) }}
            </cv-select-option>
          </cv-select>
        </div>

        <!-- Subversion selector -->
        <div class="br-mb-03">
          <cv-select
            v-model="selectedTag"
            :label="$t('install.version_label')"
            :disabled="loading.install || selectableVersions.length === 0"
          >
            <cv-select-option
              v-for="(ver, idx) in selectableVersions"
              :key="ver.tag"
              :value="ver.tag"
            >
              {{ formatVersionLabel(ver, idx) }}
            </cv-select-option>
          </cv-select>
        </div>

        <div v-if="hasTestingVersions" class="br-mb-05">
          <cv-checkbox
            v-model="includeTestingVersions"
            value="includeTestingVersions"
            :label="$t('install.include_testing_versions')"
            :disabled="loading.install"
          />
        </div>

        <NsInlineNotification
          v-if="selectableVersions.length === 0"
          kind="warning"
          :title="$t('install.no_versions_title')"
          :description="$t('install.no_versions_desc')"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <!-- Pin & version track -->
        <div v-if="selectedRepo" class="br-mb-03">
          <cv-checkbox
            v-model="pinToRepo"
            value="pinToRepo"
            :label="$t('install.pin_to_repo', { repo: selectedRepo })"
            :disabled="loading.install"
          />
        </div>

        <div v-if="selectedTag" class="br-mb-05">
          <cv-select
            v-model="trackMode"
            :label="$t('install.version_track_label')"
            :disabled="loading.install"
          >
            <cv-select-option value="latest">
              {{ $t("policy.track_latest") }}
            </cv-select-option>
            <cv-select-option v-if="parsedSelectedTag" value="major">
              {{
                $t("policy.track_major", {
                  track: parsedSelectedTag.major + ".x",
                })
              }}
            </cv-select-option>
            <cv-select-option v-if="parsedSelectedTag" value="minor">
              {{
                $t("policy.track_minor", {
                  track:
                    parsedSelectedTag.major +
                    "." +
                    parsedSelectedTag.minor +
                    ".x",
                })
              }}
            </cv-select-option>
            <cv-select-option v-if="parsedSelectedTag" value="pin">
              {{
                $t("policy.track_pin", {
                  version: selectedTag,
                })
              }}
            </cv-select-option>
          </cv-select>
        </div>

        <!-- Node selector -->
        <div class="br-mb-05">
          <cv-select
            v-model="selectedNode"
            :label="$t('install.node_label')"
            :disabled="loading.install || eligibleNodeOptions.length === 0"
          >
            <cv-select-option
              v-for="node in nodeOptions"
              :key="node.node_id"
              :value="String(node.node_id)"
              :disabled="!node.eligible"
            >
              {{ formatNodeLabel(node) }}
            </cv-select-option>
          </cv-select>
          <NsInlineNotification
            v-if="eligibleNodeOptions.length === 0"
            kind="error"
            :title="$t('install.no_eligible_node_title')"
            :description="$t('install.no_eligible_node_desc')"
            :showCloseButton="false"
            class="br-mt-04"
          />
        </div>

        <!-- Optional volume mountpoints -->
        <div v-if="volumeNames.length > 0 && mountpoints.length > 1">
          <h6 class="br-mb-03">{{ $t("install.volumes_title") }}</h6>
          <div v-for="vol in volumeNames" :key="vol" class="br-mb-03">
            <cv-select
              v-model="selectedVolumes[vol]"
              :label="vol"
              :disabled="loading.install || loading.mountpoints"
            >
              <cv-select-option
                v-for="mp in mountpoints"
                :key="mp.path"
                :value="mp.path"
              >
                {{ mp.ui_name || mp.path }} ({{ mp.path }})
              </cv-select-option>
            </cv-select>
          </div>
        </div>
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.cancel") }}</template>
    <template slot="primary-button">{{ $t("install.confirm") }}</template>
  </NsModal>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import { TaskService, UtilService } from "@nethserver/ns8-ui-lib";
import TaskEventsMixin from "@/mixins/taskEvents";
import {
  buildTrackFromMode,
  compareSemver,
  parseSemverTag,
} from "@/utils/versionTrack";

export default {
  name: "InstallSubversionModal",
  mixins: [TaskService, UtilService, TaskEventsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    app: {
      type: Object,
      default: null,
    },
    initialRepo: {
      type: String,
      default: "",
    },
    nodes: {
      type: Array,
      default: () => [],
    },
    subscriptionIsActive: {
      type: Boolean,
      default: false,
    },
    autoPinDefault: {
      type: Boolean,
      default: true,
    },
  },
  data() {
    return {
      selectedRepo: "",
      selectedTag: "",
      includeTestingVersions: false,
      pinToRepo: true,
      trackMode: "latest",
      selectedNode: "",
      mountpoints: [],
      selectedVolumes: {},
      loading: {
        install: false,
        mountpoints: false,
      },
      error: {
        install: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core"]),
    displayName() {
      return this.app ? this.app.name || this.app.id : "";
    },
    offers() {
      if (!this.app) {
        return [];
      }
      return Array.isArray(this.app.repositories) ? this.app.repositories : [];
    },
    currentOffer() {
      return (
        this.offers.find((o) => o.name === this.selectedRepo) ||
        this.offers[0] ||
        null
      );
    },
    allOfferVersions() {
      if (!this.currentOffer) {
        return [];
      }
      return Array.isArray(this.currentOffer.all_versions)
        ? this.currentOffer.all_versions
        : this.currentOffer.versions || [];
    },
    hasTestingVersions() {
      return this.allOfferVersions.some((v) => Boolean(v.testing));
    },
    selectableVersions() {
      if (this.includeTestingVersions) {
        return this.allOfferVersions;
      }
      const stable = this.allOfferVersions.filter((v) => !v.testing);
      return stable.length > 0 ? stable : [];
    },
    currentVersionObj() {
      return (
        this.selectableVersions.find((v) => v.tag === this.selectedTag) ||
        this.allOfferVersions.find((v) => v.tag === this.selectedTag) ||
        null
      );
    },
    parsedSelectedTag() {
      return parseSemverTag(this.selectedTag);
    },
    showRootfullWarning() {
      if (this.currentVersionObj) {
        return Boolean(this.currentVersionObj.rootfull);
      }
      return Boolean(this.app && this.app.rootfull);
    },
    volumeNames() {
      const labels =
        (this.currentVersionObj && this.currentVersionObj.labels) || {};
      const raw = String(labels["org.nethserver.volumes"] || "").trim();
      return raw ? raw.split(/\s+/).filter(Boolean) : [];
    },
    nodeOptions() {
      const eligibleNodes = (this.nodes || []).filter((n) => !n.nomodules);
      const installed = (this.app && this.app.installed) || [];
      const labels =
        (this.currentVersionObj && this.currentVersionObj.labels) || {};
      const maxPerNode =
        parseInt(labels["org.nethserver.max-per-node"], 10) || 9999;
      const minCoreStr = String(labels["org.nethserver.min-core"] || "").trim();
      const minCoreParsed = parseSemverTag(minCoreStr);

      return eligibleNodes.map((node) => {
        const count = installed.filter(
          (inst) => String(inst.node) === String(node.node_id)
        ).length;
        let eligible = true;
        let reason = "";
        if (count >= maxPerNode) {
          eligible = false;
          reason = this.$t("install.reject_max_per_node", { max: maxPerNode });
        } else if (minCoreParsed) {
          const nodeParsed = parseSemverTag(node.core_version);
          if (nodeParsed && compareSemver(nodeParsed, minCoreParsed) < 0) {
            eligible = false;
            reason = this.$t("install.reject_min_core", { min: minCoreStr });
          }
        }
        return {
          ...node,
          instances: count,
          eligible,
          reason,
        };
      });
    },
    eligibleNodeOptions() {
      return this.nodeOptions.filter((n) => n.eligible);
    },
    canInstall() {
      return Boolean(
        this.app &&
          this.app.source &&
          this.selectedTag &&
          this.selectedNode &&
          this.eligibleNodeOptions.some(
            (n) => String(n.node_id) === String(this.selectedNode)
          )
      );
    },
  },
  watch: {
    isShown(val) {
      if (val) {
        this.initForm();
      }
    },
    selectedRepo() {
      this.syncVersionsForCurrentOffer();
    },
    includeTestingVersions() {
      this.ensureValidSelectedTag();
    },
    selectedTag() {
      this.ensureValidSelectedNode();
      this.syncVolumeDefaults();
      if (
        this.selectedNode &&
        this.volumeNames.length > 0 &&
        this.mountpoints.length === 0
      ) {
        this.loadMountpoints(this.selectedNode);
      }
    },
    selectedNode(newNode) {
      if (newNode && this.volumeNames.length > 0) {
        this.loadMountpoints(newNode);
      }
    },
  },
  methods: {
    initForm() {
      this.error.install = "";
      this.loading.install = false;
      this.pinToRepo = Boolean(this.autoPinDefault);
      this.trackMode = "latest";
      this.mountpoints = [];
      this.selectedVolumes = {};

      if (
        this.initialRepo &&
        this.offers.some((o) => o.name === this.initialRepo)
      ) {
        this.selectedRepo = this.initialRepo;
      } else if (this.offers.length > 0) {
        this.selectedRepo = this.offers[0].name;
      } else {
        this.selectedRepo = "";
      }

      this.syncVersionsForCurrentOffer();
      this.ensureValidSelectedNode();
      if (this.selectedNode && this.volumeNames.length > 0) {
        this.loadMountpoints(this.selectedNode);
      }
    },
    syncVersionsForCurrentOffer() {
      const offer = this.currentOffer;
      if (!offer) {
        this.includeTestingVersions = false;
        this.selectedTag = "";
        return;
      }
      const hasStable = this.allOfferVersions.some((v) => !v.testing);
      this.includeTestingVersions = Boolean(offer.testing || !hasStable);
      this.ensureValidSelectedTag();
    },
    ensureValidSelectedTag() {
      if (this.selectableVersions.some((v) => v.tag === this.selectedTag)) {
        return;
      }
      this.selectedTag =
        this.selectableVersions.length > 0
          ? this.selectableVersions[0].tag
          : "";
    },
    ensureValidSelectedNode() {
      if (
        this.eligibleNodeOptions.some(
          (n) => String(n.node_id) === String(this.selectedNode)
        )
      ) {
        return;
      }
      this.selectedNode =
        this.eligibleNodeOptions.length > 0
          ? String(this.eligibleNodeOptions[0].node_id)
          : "";
    },
    syncVolumeDefaults() {
      const defaultPath =
        this.mountpoints.length > 0 ? this.mountpoints[0].path : "/";
      const next = {};
      for (const vol of this.volumeNames) {
        next[vol] = this.selectedVolumes[vol] || defaultPath;
      }
      this.selectedVolumes = next;
    },
    formatOfferLabel(offer) {
      const parts = [`${offer.name} (P:${offer.priority})`];
      if (offer.testing) {
        parts.push(`[${this.$t("common.testing")}]`);
      }
      return parts.join(" ");
    },
    formatVersionLabel(ver, idx) {
      const tags = [];
      if (idx === 0 && !ver.testing) {
        tags.push(this.$t("install.latest_stable"));
      }
      if (ver.testing) {
        tags.push(this.$t("common.testing"));
      }
      if (ver.rootfull) {
        tags.push(this.$t("common.rootfull"));
      }
      return tags.length > 0 ? `${ver.tag} (${tags.join(", ")})` : ver.tag;
    },
    formatNodeLabel(node) {
      const base = node.ui_name
        ? `${node.ui_name} (${this.$t("status.node")} ${node.node_id})`
        : `${this.$t("status.node")} ${node.node_id}`;
      if (!node.eligible && node.reason) {
        return `${base} — ${node.reason}`;
      }
      return `${base} (Core ${node.core_version})`;
    },
    async loadMountpoints(nodeId) {
      this.loading.mountpoints = true;
      const taskAction = "list-mountpoints";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: () => {
          this.mountpoints = [];
          this.loading.mountpoints = false;
        },
        completed: (taskContext, taskResult) => {
          const out = taskResult.output || {};
          const list = [];
          if (out.default_disk) {
            list.push(out.default_disk);
          }
          for (const mp of out.mountpoints || []) {
            list.push(mp);
          }
          this.mountpoints = list;
          this.syncVolumeDefaults();
          this.loading.mountpoints = false;
        },
      });

      const [err] = await to(
        this.createNodeTaskForApp(nodeId, {
          action: taskAction,
          extra: {
            title: this.$t("action.list-mountpoints"),
            isNotificationHidden: true,
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.mountpoints = [];
        this.loading.mountpoints = false;
      }
    },
    async installModule() {
      if (!this.canInstall) {
        return;
      }
      this.loading.install = true;
      this.error.install = "";
      const taskAction = "add-module";
      const eventId = this.getUuid();
      const imageUrl = `${this.app.source}:${this.selectedTag}`;
      const payload = {
        image: imageUrl,
        node: parseInt(this.selectedNode, 10),
      };
      if (this.volumeNames.length > 0 && this.mountpoints.length > 1) {
        payload.volumes = { ...this.selectedVolumes };
      }

      const desiredRepo = this.pinToRepo ? this.selectedRepo : "";
      const desiredTrack = buildTrackFromMode(this.trackMode, this.selectedTag);

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.install = this.$t("error.generic_error");
          this.loading.install = false;
        },
        validationFailed: (validationErrors) => {
          this.loading.install = false;
          const first = (validationErrors || [])[0];
          this.error.install = first
            ? `${first.field}: ${first.error}`
            : this.$t("error.validation_error");
        },
        completed: async (taskContext, taskResult) => {
          const newModuleId = taskResult.output && taskResult.output.module_id;
          if (newModuleId && (desiredRepo || desiredTrack)) {
            await this.saveNewInstancePolicy(
              newModuleId,
              desiredRepo,
              desiredTrack
            );
          }
          this.loading.install = false;
          this.$emit("installed", {
            moduleId: newModuleId,
            image: imageUrl,
          });
          this.$emit("hide");
        },
      });

      const [err] = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: payload,
          extra: {
            title: this.$t("install.task_title", {
              name: this.displayName,
              version: this.selectedTag,
            }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.error.install = this.getErrorMessage(err);
        this.loading.install = false;
      }
    },
    saveNewInstancePolicy(moduleId, repository, versionTrack) {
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
            instance: moduleId,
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
      if (!this.loading.install) {
        this.$emit("hide");
      }
    },
  },
};
</script>
