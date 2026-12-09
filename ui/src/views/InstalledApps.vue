<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column>
        <div class="br-page-header">
          <div>
            <h2>{{ $t("installed.title") }}</h2>
            <p class="br-muted">{{ $t("installed.subtitle") }}</p>
          </div>
          <div class="br-page-actions">
            <NsButton
              v-if="updatableInstances.length > 0"
              kind="primary"
              :icon="Upgrade20"
              :loading="loading.updateAll"
              :disabled="loading.updateAll || overviewLoading"
              @click="showUpdateAllModal = true"
            >
              {{
                $t("installed.update_all", {
                  count: updatableInstances.length,
                })
              }}
            </NsButton>
            <NsButton
              kind="secondary"
              :icon="Renew20"
              :loading="overviewLoading"
              :disabled="overviewLoading"
              @click="refreshAll"
            >
              {{ $t("common.refresh") }}
            </NsButton>
          </div>
        </div>
      </cv-column>
    </cv-row>

    <cv-row v-if="overviewError">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-overview')"
          :description="overviewError"
          :showCloseButton="false"
          class="br-mb-05"
        />
      </cv-column>
    </cv-row>

    <!-- KPI strip -->
    <cv-row v-if="overview">
      <cv-column>
        <div class="br-kpi-strip">
          <cv-tile light class="br-kpi-tile">
            <div class="br-kpi-value">{{ installedApps.length }}</div>
            <div class="br-kpi-label">{{ $t("installed.kpi_total") }}</div>
          </cv-tile>
          <cv-tile light class="br-kpi-tile">
            <div class="br-kpi-value">{{ updatableInstances.length }}</div>
            <div class="br-kpi-label">{{ $t("installed.kpi_updates") }}</div>
          </cv-tile>
          <cv-tile light class="br-kpi-tile">
            <div class="br-kpi-value">{{ trackedCount }}</div>
            <div class="br-kpi-label">{{ $t("installed.kpi_policies") }}</div>
          </cv-tile>
          <cv-tile light class="br-kpi-tile">
            <div class="br-kpi-value">{{ missingRepoCount }}</div>
            <div class="br-kpi-label">{{ $t("installed.kpi_warnings") }}</div>
          </cv-tile>
          <cv-tile
            v-if="cveEnabled && hasInstanceCveData"
            light
            class="br-kpi-tile br-kpi-clickable is-cve"
            :class="{ 'is-active': filterMode === 'cve_alerts' }"
            role="button"
            tabindex="0"
            @click="
              filterMode = filterMode === 'cve_alerts' ? 'all' : 'cve_alerts'
            "
            @keydown.enter.prevent="
              filterMode = filterMode === 'cve_alerts' ? 'all' : 'cve_alerts'
            "
          >
            <div class="br-kpi-value">{{ cveAlertCount }}</div>
            <div class="br-kpi-label">{{ $t("installed.kpi_cve_alerts") }}</div>
          </cv-tile>
        </div>
      </cv-column>
    </cv-row>

    <!-- Filter bar -->
    <cv-row v-if="overview">
      <cv-column>
        <cv-tile light class="br-mb-05">
          <div class="br-toolbar">
            <div class="br-toolbar-grow">
              <cv-search
                v-model.trim="searchQuery"
                :label="$t('installed.search_placeholder')"
                :placeholder="$t('installed.search_placeholder')"
                size="lg"
              />
            </div>
            <div class="br-toolbar-filter">
              <cv-select
                v-model="filterMode"
                :label="$t('installed.filter_label')"
              >
                <cv-select-option value="all">{{
                  $t("installed.filter_all")
                }}</cv-select-option>
                <cv-select-option value="updates">{{
                  $t("installed.filter_updates")
                }}</cv-select-option>
                <cv-select-option value="policies">{{
                  $t("installed.filter_policies")
                }}</cv-select-option>
                <cv-select-option value="warnings">{{
                  $t("installed.filter_warnings")
                }}</cv-select-option>
                <cv-select-option v-if="cveEnabled" value="cve_alerts">{{
                  $t("installed.filter_cve_alerts")
                }}</cv-select-option>
              </cv-select>
            </div>
          </div>
        </cv-tile>
      </cv-column>
    </cv-row>

    <!-- Loading skeleton -->
    <cv-row v-if="overviewLoading && !overview">
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text :paragraph="true" :line-count="8" />
        </cv-tile>
      </cv-column>
    </cv-row>

    <!-- Empty state -->
    <cv-row v-else-if="filteredInstances.length === 0">
      <cv-column>
        <cv-tile light>
          <NsEmptyState :title="$t('installed.empty_title')">
            <template slot="description">
              <p>{{ $t("installed.empty_desc") }}</p>
            </template>
          </NsEmptyState>
        </cv-tile>
      </cv-column>
    </cv-row>

    <!-- Installed instances cards -->
    <cv-row v-else>
      <cv-column>
        <div class="br-card-grid">
          <div
            v-for="inst in filteredInstances"
            :key="inst.id"
            class="br-app-card"
          >
            <div>
              <div class="br-app-card-head">
                <div class="br-app-logo">
                  <img
                    :src="safeLogo(inst)"
                    :alt="inst.name"
                    loading="lazy"
                    @error="onImgError"
                  />
                </div>
                <div class="br-app-title-wrap">
                  <div class="br-app-name">
                    {{ inst.ui_name || inst.name }}
                    <span class="br-muted">({{ inst.id }})</span>
                  </div>
                  <div class="br-app-source">{{ inst.source }}</div>
                </div>
              </div>

              <NsInlineNotification
                v-if="inst.repository_missing"
                kind="warning"
                :title="$t('installed.pinned_repo_missing_title')"
                :description="
                  $t('installed.pinned_repo_missing_desc', {
                    repo: inst.repository,
                  })
                "
                :showCloseButton="false"
                class="br-mb-03"
              />

              <div
                v-if="inst.cve"
                class="br-cve-strip"
                :class="'risk-' + instanceCveRisk(inst.cve)"
              >
                <div class="br-gap-03">
                  <NsTag
                    :kind="instanceCveTagKind(inst.cve)"
                    size="sm"
                    :label="instanceCveLabel(inst.cve)"
                  />
                  <span
                    v-if="
                      inst.cve.version_match === 'latest' &&
                      inst.cve.matched_version
                    "
                    class="br-muted"
                  >
                    {{
                      $t("cve.scanned_latest_note", {
                        version: inst.cve.matched_version,
                      })
                    }}
                  </span>
                </div>
                <a
                  v-if="safeUrl(inst.cve.report_url)"
                  :href="inst.cve.report_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="br-cve-link"
                >
                  {{ $t("cve.scanner_link_short") }} ↗
                </a>
              </div>

              <div class="br-tag-row">
                <NsTag
                  kind="gray"
                  size="sm"
                  :label="`${$t('status.node')} ${inst.node}${
                    inst.node_ui_name ? ' · ' + inst.node_ui_name : ''
                  }`"
                />
                <NsTag kind="teal" size="sm" :label="`v${inst.version}`" />
                <NsTag
                  v-if="inst.update"
                  kind="blue"
                  size="sm"
                  :label="
                    $t('installed.update_badge', { version: inst.update })
                  "
                />
                <NsTag
                  v-else-if="
                    inst.available_versions &&
                    inst.available_versions.length > 0
                  "
                  kind="purple"
                  size="sm"
                  :label="
                    $t('installed.other_versions_badge', {
                      count: inst.available_versions.length,
                    })
                  "
                />
                <NsTag
                  v-if="inst.repository"
                  kind="cyan"
                  size="sm"
                  :label="
                    $t('installed.pinned_badge', { repo: inst.repository })
                  "
                />
                <NsTag
                  v-else-if="inst.effective_repository"
                  kind="warm-gray"
                  size="sm"
                  :label="
                    $t('installed.auto_repo_badge', {
                      repo: inst.effective_repository,
                    })
                  "
                />
                <NsTag
                  v-if="inst.version_track"
                  kind="magenta"
                  size="sm"
                  :label="
                    $t('installed.track_badge', { track: inst.version_track })
                  "
                />
                <NsTag
                  v-if="inst.rootfull"
                  kind="red"
                  size="sm"
                  :label="$t('common.rootfull')"
                />
              </div>
            </div>

            <div class="br-card-footer">
              <div class="br-gap-03">
                <NsButton
                  v-if="hasAnyUpgradeTarget(inst)"
                  :kind="inst.update ? 'primary' : 'tertiary'"
                  size="small"
                  :icon="Upgrade20"
                  @click="openUpdateModal(inst)"
                >
                  {{
                    inst.update
                      ? $t("installed.update_btn")
                      : $t("installed.pick_subversion_btn")
                  }}
                </NsButton>
                <NsButton
                  kind="secondary"
                  size="small"
                  :icon="Pin20"
                  @click="openPolicyModal(inst)"
                >
                  {{ $t("installed.policy_btn") }}
                </NsButton>
                <NsButton
                  v-if="findAvailableModule(inst.source)"
                  kind="ghost"
                  size="small"
                  :icon="Add20"
                  @click="openAddInstanceModal(inst)"
                >
                  {{ $t("installed.add_instance_btn") }}
                </NsButton>
              </div>
            </div>
          </div>
        </div>
      </cv-column>
    </cv-row>

    <UpdateSubversionModal
      :isShown="showUpdateModal"
      :instance="selectedInstance"
      @hide="showUpdateModal = false"
      @updated="onInstanceUpdated"
    />

    <InstancePolicyModal
      :isShown="showPolicyModal"
      :instance="selectedInstance"
      :repositories="repositories"
      @hide="showPolicyModal = false"
      @saved="refreshAll"
    />

    <InstallSubversionModal
      :isShown="showInstallModal"
      :app="installApp"
      :initialRepo="installInitialRepo"
      :nodes="clusterNodes"
      :subscriptionIsActive="subscriptionIsActive"
      :autoPinDefault="autoPinDefault"
      @hide="showInstallModal = false"
      @installed="refreshAll"
    />

    <!-- Batch Update Confirmation Modal -->
    <NsModal
      size="default"
      :visible="showUpdateAllModal"
      :primary-button-disabled="loading.updateAll"
      :isLoading="loading.updateAll"
      @modal-hidden="showUpdateAllModal = false"
      @primary-click="confirmUpdateAll"
    >
      <template slot="title">
        {{
          $t("installed.update_all_confirm_title", {
            count: updatableInstances.length,
          })
        }}
      </template>
      <template slot="content">
        <p class="br-mb-05">{{ $t("installed.update_all_confirm_desc") }}</p>
        <NsInlineNotification
          v-if="updatableRootfullInstances.length > 0"
          kind="warning"
          :title="
            subscriptionIsActive
              ? $t('install.rootfull_subscription_warning_title')
              : $t('install.rootfull_warning_title')
          "
          :description="
            $t('installed.update_all_rootfull_warning', {
              instances: updatableRootfullInstances.map((i) => i.id).join(', '),
            })
          "
          :showCloseButton="false"
          class="br-mb-05"
        />
        <cv-structured-list condensed>
          <template slot="headings">
            <cv-structured-list-heading>{{
              $t("installed.col_instance")
            }}</cv-structured-list-heading>
            <cv-structured-list-heading>{{
              $t("installed.col_transition")
            }}</cv-structured-list-heading>
            <cv-structured-list-heading>{{
              $t("install.repository_label")
            }}</cv-structured-list-heading>
          </template>
          <template slot="items">
            <cv-structured-list-item
              v-for="inst in updatableInstances"
              :key="inst.id"
            >
              <cv-structured-list-data>
                <strong>{{ inst.id }}</strong>
                <NsTag
                  v-if="isInstanceUpdateRootfull(inst)"
                  kind="red"
                  size="sm"
                  :label="$t('common.rootfull')"
                />
              </cv-structured-list-data>
              <cv-structured-list-data class="br-mono">
                {{ inst.version }} → {{ inst.update }}
              </cv-structured-list-data>
              <cv-structured-list-data>
                {{ inst.effective_repository || "-" }}
              </cv-structured-list-data>
            </cv-structured-list-item>
          </template>
        </cv-structured-list>
      </template>
      <template slot="secondary-button">{{ $t("common.cancel") }}</template>
      <template slot="primary-button">{{
        $t("installed.update_all_confirm_btn")
      }}</template>
    </NsModal>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import Renew20 from "@carbon/icons-vue/es/renew/20";
import Upgrade20 from "@carbon/icons-vue/es/upgrade/20";
import Pin20 from "@carbon/icons-vue/es/pin/20";
import Add20 from "@carbon/icons-vue/es/add/20";
import { mapState } from "vuex";
import { PageTitleService, UtilService } from "@nethserver/ns8-ui-lib";
import AppRoutingMixin from "@/mixins/appRouting";
import OverviewLoaderMixin from "@/mixins/overviewLoader";
import UpdateSubversionModal from "@/components/UpdateSubversionModal.vue";
import InstancePolicyModal from "@/components/InstancePolicyModal.vue";
import InstallSubversionModal from "@/components/InstallSubversionModal.vue";
import { isSafeHttpUrl } from "@/utils/safeUrl";
import {
  cveHasCriticalOrKev,
  cveRiskLevel,
  cveTagKind,
  formatCveShortLabel,
} from "@/utils/cveStatus";

export default {
  name: "InstalledApps",
  components: {
    UpdateSubversionModal,
    InstancePolicyModal,
    InstallSubversionModal,
  },
  mixins: [AppRoutingMixin, UtilService, PageTitleService, OverviewLoaderMixin],
  pageTitle() {
    return this.$t("installed.title") + " - " + this.appName;
  },
  data() {
    return {
      Renew20,
      Upgrade20,
      Pin20,
      Add20,
      q: {
        page: "installed",
      },
      urlCheckInterval: null,
      searchQuery: "",
      filterMode: "all",
      loading: {
        updateAll: false,
      },
      showUpdateModal: false,
      showPolicyModal: false,
      showUpdateAllModal: false,
      selectedInstance: null,
      showInstallModal: false,
      installApp: null,
      installInitialRepo: "",
    };
  },
  computed: {
    ...mapState(["appName"]),
    installedApps() {
      return (this.overview && this.overview.installed_apps) || [];
    },
    availableModules() {
      return (this.overview && this.overview.available_modules) || [];
    },
    repositories() {
      return (this.overview && this.overview.repositories) || [];
    },
    clusterNodes() {
      return (this.overview && this.overview.nodes) || [];
    },
    subscriptionIsActive() {
      return Boolean(this.overview && this.overview.subscription_is_active);
    },
    autoPinDefault() {
      if (this.overview && this.overview.config) {
        return this.overview.config.auto_pin_on_install !== false;
      }
      return true;
    },
    updatableInstances() {
      return this.installedApps.filter(
        (inst) => Boolean(inst.update) && !inst.repository_missing
      );
    },
    updatableRootfullInstances() {
      return this.updatableInstances.filter((inst) =>
        this.isInstanceUpdateRootfull(inst)
      );
    },
    trackedCount() {
      return this.installedApps.filter((inst) =>
        Boolean(inst.repository || inst.version_track)
      ).length;
    },
    missingRepoCount() {
      return this.installedApps.filter((inst) =>
        Boolean(inst.repository_missing)
      ).length;
    },
    cveEnabled() {
      const meta = this.overview && this.overview.cve;
      return Boolean(!meta || meta.enabled !== false);
    },
    hasInstanceCveData() {
      return this.installedApps.some((inst) => Boolean(inst.cve));
    },
    cveAlertCount() {
      return this.installedApps.filter((inst) => cveHasCriticalOrKev(inst.cve))
        .length;
    },
    filteredInstances() {
      const q = this.searchQuery.toLowerCase();
      return this.installedApps.filter((inst) => {
        if (this.filterMode === "updates" && !inst.update) {
          return false;
        }
        if (
          this.filterMode === "policies" &&
          !inst.repository &&
          !inst.version_track
        ) {
          return false;
        }
        if (this.filterMode === "warnings" && !inst.repository_missing) {
          return false;
        }
        if (
          this.filterMode === "cve_alerts" &&
          !cveHasCriticalOrKev(inst.cve)
        ) {
          return false;
        }
        if (q) {
          const hay = [
            inst.id,
            inst.name,
            inst.ui_name,
            inst.source,
            inst.repository || "",
            inst.effective_repository || "",
            inst.version_track || "",
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) {
            return false;
          }
        }
        return true;
      });
    },
  },
  beforeRouteEnter(toRoute, from, next) {
    next((vm) => {
      vm.watchQueryData(vm);
      vm.urlCheckInterval = vm.initUrlBindingForApp(vm, vm.q.page);
    });
  },
  beforeRouteLeave(toRoute, from, next) {
    clearInterval(this.urlCheckInterval);
    next();
  },
  created() {
    if (!this.overview) {
      this.loadOverview({ includeCatalog: true, forceRefresh: false });
    }
  },
  methods: {
    refreshAll() {
      this.loadOverview({ includeCatalog: true, forceRefresh: true });
    },
    safeLogo(inst) {
      return isSafeHttpUrl(inst.logo)
        ? inst.logo
        : require("@/assets/module_default_logo.png");
    },
    safeUrl(url) {
      return isSafeHttpUrl(url);
    },
    instanceCveRisk(cve) {
      return cveRiskLevel(cve);
    },
    instanceCveTagKind(cve) {
      return cveTagKind(cve);
    },
    instanceCveLabel(cve) {
      return formatCveShortLabel(cve, (k, p) => this.$t(k, p));
    },
    onImgError(evt) {
      if (evt && evt.target) {
        evt.target.src = require("@/assets/module_default_logo.png");
      }
    },
    hasAnyUpgradeTarget(inst) {
      if (inst.update) {
        return true;
      }
      return (inst.offers || []).some(
        (offer) => (offer.available_versions || []).length > 0
      );
    },
    findAvailableModule(source) {
      return this.availableModules.find((m) => m.source === source) || null;
    },
    openUpdateModal(inst) {
      this.selectedInstance = inst;
      this.showUpdateModal = true;
    },
    openPolicyModal(inst) {
      this.selectedInstance = inst;
      this.showPolicyModal = true;
    },
    openAddInstanceModal(inst) {
      const mod = this.findAvailableModule(inst.source);
      if (!mod) {
        return;
      }
      this.installApp = mod;
      this.installInitialRepo =
        inst.effective_repository || inst.repository || mod.repository || "";
      this.showInstallModal = true;
    },
    isInstanceUpdateRootfull(inst) {
      if (inst.rootfull) {
        return true;
      }
      const target = (inst.available_versions || []).find(
        (v) => v.tag === inst.update
      );
      return Boolean(target && target.rootfull);
    },
    onInstanceUpdated() {
      this.refreshAll();
    },
    async confirmUpdateAll() {
      this.showUpdateAllModal = false;
      await this.updateAllInstances();
    },
    async updateAllInstances() {
      const targets = this.updatableInstances;
      if (targets.length === 0) {
        return;
      }
      this.loading.updateAll = true;
      let succeeded = 0;
      let failed = 0;

      // Group instances that share the exact same target module_url
      const groups = new Map();
      for (const inst of targets) {
        const url = `${inst.source}:${inst.update}`;
        if (!groups.has(url)) {
          groups.set(url, []);
        }
        groups.get(url).push(inst.id);
      }

      for (const [moduleUrl, instanceIds] of groups.entries()) {
        const ok = await this.runSingleGroupUpdate(moduleUrl, instanceIds);
        if (ok) {
          succeeded += instanceIds.length;
        } else {
          failed += instanceIds.length;
        }
      }

      this.loading.updateAll = false;
      this.createNotificationForApp({
        title: this.$t("installed.update_all_done_title"),
        description: this.$t("installed.update_all_done_desc", {
          succeeded,
          failed,
        }),
        type: failed === 0 ? "success" : "warning",
      });
      this.refreshAll();
    },
    runSingleGroupUpdate(moduleUrl, instanceIds) {
      return new Promise((resolve) => {
        const taskAction = "update-module";
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
          aborted: () => resolve(false),
          validationFailed: () => resolve(false),
          completed: () => resolve(true),
        });

        to(
          this.createClusterTaskForApp({
            action: taskAction,
            data: {
              module_url: moduleUrl,
              instances: instanceIds,
            },
            extra: {
              title: this.$t("update.task_title", {
                instance: instanceIds.join(", "),
                version: moduleUrl.split(":").pop(),
              }),
              description: this.$t("common.processing"),
              eventId,
            },
          })
        ).then(([err]) => {
          if (err) {
            cleanup();
            resolve(false);
          }
        });
      });
    },
  },
};
</script>
