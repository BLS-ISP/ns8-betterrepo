<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <cv-grid fullWidth>
    <cv-row>
      <cv-column class="page-title">
        <h2>{{ $t("settings.title") }}</h2>
      </cv-column>
    </cv-row>
    <cv-row v-if="error.getConfiguration">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.get-configuration')"
          :description="error.getConfiguration"
          :showCloseButton="false"
        />
      </cv-column>
    </cv-row>
    <cv-row>
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text
            v-if="loading.getConfiguration"
            :paragraph="true"
            :line-count="8"
          />
          <cv-form v-else @submit.prevent="configureModule">
            <NsToggle
              :label="$t('settings.catalog_enabled')"
              value="catalogEnabled"
              :form-item="true"
              v-model="catalogEnabled"
              :disabled="loading.configureModule"
              class="mg-bottom-lg"
            >
              <template slot="tooltip">
                <span>{{ $t("settings.catalog_enabled_tooltip") }}</span>
              </template>
              <template slot="text-left">{{ $t("common.disabled") }}</template>
              <template slot="text-right">{{ $t("common.enabled") }}</template>
            </NsToggle>

            <div class="br-mb-05">
              <NsTextInput
                :label="$t('settings.catalog_url')"
                v-model.trim="catalogUrl"
                :placeholder="defaultCatalogUrl"
                :helper-text="$t('settings.catalog_url_helper')"
                :invalid-message="error.catalog_url"
                :disabled="loading.configureModule || !catalogEnabled"
                ref="catalog_url"
              />
              <NsButton
                v-if="catalogUrl !== defaultCatalogUrl && catalogEnabled"
                kind="ghost"
                size="small"
                :icon="Reset20"
                type="button"
                @click="catalogUrl = defaultCatalogUrl"
                :disabled="loading.configureModule"
              >
                {{ $t("settings.reset_default_url") }}
              </NsButton>
            </div>

            <NsToggle
              :label="$t('settings.cve_enabled')"
              value="cveEnabled"
              :form-item="true"
              v-model="cveEnabled"
              :disabled="loading.configureModule"
              class="mg-bottom-lg"
            >
              <template slot="tooltip">
                <span>{{ $t("settings.cve_enabled_tooltip") }}</span>
              </template>
              <template slot="text-left">{{ $t("common.disabled") }}</template>
              <template slot="text-right">{{ $t("common.enabled") }}</template>
            </NsToggle>

            <div class="br-mb-05">
              <NsTextInput
                :label="$t('settings.cve_url')"
                v-model.trim="cveUrl"
                :placeholder="defaultCveUrl"
                :helper-text="$t('settings.cve_url_helper')"
                :invalid-message="error.cve_url"
                :disabled="loading.configureModule || !cveEnabled"
                ref="cve_url"
              />
              <div class="br-gap-03 br-mt-04">
                <NsButton
                  v-if="cveUrl !== defaultCveUrl && cveEnabled"
                  kind="ghost"
                  size="small"
                  :icon="Reset20"
                  type="button"
                  @click="cveUrl = defaultCveUrl"
                  :disabled="loading.configureModule"
                >
                  {{ $t("settings.reset_default_url") }}
                </NsButton>
                <cv-link
                  v-if="cveDashboardUrl"
                  :href="cveDashboardUrl"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  {{ $t("settings.open_cve_dashboard") }} ↗
                </cv-link>
              </div>
            </div>

            <NsToggle
              :label="$t('settings.show_testing_by_default')"
              value="showTestingByDefault"
              :form-item="true"
              v-model="showTestingByDefault"
              :disabled="loading.configureModule"
              class="mg-bottom-lg"
            >
              <template slot="tooltip">
                <span>{{ $t("settings.show_testing_tooltip") }}</span>
              </template>
              <template slot="text-left">{{ $t("common.disabled") }}</template>
              <template slot="text-right">{{ $t("common.enabled") }}</template>
            </NsToggle>

            <NsToggle
              :label="$t('settings.auto_pin_on_install')"
              value="autoPinOnInstall"
              :form-item="true"
              v-model="autoPinOnInstall"
              :disabled="loading.configureModule"
              class="mg-bottom-lg"
            >
              <template slot="tooltip">
                <span>{{ $t("settings.auto_pin_tooltip") }}</span>
              </template>
              <template slot="text-left">{{ $t("common.disabled") }}</template>
              <template slot="text-right">{{ $t("common.enabled") }}</template>
            </NsToggle>

            <NsInlineNotification
              v-if="error.configureModule"
              kind="error"
              :title="$t('action.configure-module')"
              :description="error.configureModule"
              :showCloseButton="false"
            />

            <div class="br-gap-03 br-mt-04">
              <NsButton
                kind="primary"
                :icon="Save20"
                :loading="loading.configureModule"
                :disabled="loading.configureModule"
              >
                {{ $t("settings.save") }}
              </NsButton>
              <NsButton
                kind="secondary"
                type="button"
                :icon="Renew20"
                :loading="loading.refreshCache"
                :disabled="loading.configureModule || loading.refreshCache"
                @click="clearAllCaches"
              >
                {{ $t("settings.clear_cache") }}
              </NsButton>
            </div>
          </cv-form>
        </cv-tile>
      </cv-column>
    </cv-row>
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import { mapState } from "vuex";
import Reset20 from "@carbon/icons-vue/es/reset/20";
import Renew20 from "@carbon/icons-vue/es/renew/20";
import {
  UtilService,
  TaskService,
  IconService,
  PageTitleService,
} from "@nethserver/ns8-ui-lib";
import AppRoutingMixin from "@/mixins/appRouting";
import OverviewLoaderMixin from "@/mixins/overviewLoader";
import { isSafeHttpsUrl } from "@/utils/safeUrl";
import { CVE_DEFAULT_DASHBOARD_URL, CVE_DEFAULT_URL } from "@/utils/cveStatus";

export default {
  name: "Settings",
  mixins: [
    TaskService,
    IconService,
    UtilService,
    AppRoutingMixin,
    PageTitleService,
    OverviewLoaderMixin,
  ],
  pageTitle() {
    return this.$t("settings.title") + " - " + this.appName;
  },
  data() {
    return {
      Reset20,
      Renew20,
      q: {
        page: "settings",
      },
      urlCheckInterval: null,
      catalogEnabled: true,
      catalogUrl: "",
      defaultCatalogUrl: "https://nethserver.github.io/ns8-apps/catalog.json",
      cveEnabled: true,
      cveUrl: "",
      defaultCveUrl: CVE_DEFAULT_URL,
      showTestingByDefault: false,
      autoPinOnInstall: true,
      loading: {
        getConfiguration: false,
        configureModule: false,
        refreshCache: false,
      },
      error: {
        getConfiguration: "",
        configureModule: "",
        catalog_url: "",
        cve_url: "",
      },
    };
  },
  computed: {
    ...mapState(["instanceName", "core", "appName"]),
    cveDashboardUrl() {
      const raw = this.cveUrl || this.defaultCveUrl;
      if (!isSafeHttpsUrl(raw)) {
        return CVE_DEFAULT_DASHBOARD_URL;
      }
      if (raw.endsWith(".json") || raw.endsWith(".gz")) {
        return raw.slice(0, raw.lastIndexOf("/") + 1);
      }
      return raw;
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
    this.getConfiguration();
  },
  methods: {
    async getConfiguration() {
      this.loading.getConfiguration = true;
      this.error.getConfiguration = "";
      const taskAction = "get-configuration";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.getConfiguration = this.$t("error.generic_error");
          this.loading.getConfiguration = false;
        },
        completed: (taskContext, taskResult) => {
          const config = taskResult.output || {};
          this.catalogEnabled = config.catalog_enabled !== false;
          this.catalogUrl = config.catalog_url || this.defaultCatalogUrl;
          this.defaultCatalogUrl =
            config.default_catalog_url || this.defaultCatalogUrl;
          this.cveEnabled = config.cve_enabled !== false;
          this.cveUrl = config.cve_url || this.defaultCveUrl;
          this.defaultCveUrl = config.default_cve_url || this.defaultCveUrl;
          this.showTestingByDefault = Boolean(config.show_testing_by_default);
          this.autoPinOnInstall = config.auto_pin_on_install !== false;
          this.loading.getConfiguration = false;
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
        this.error.getConfiguration = this.getErrorMessage(err);
        this.loading.getConfiguration = false;
      }
    },
    validateForm() {
      this.error.catalog_url = "";
      this.error.cve_url = "";
      this.error.configureModule = "";
      if (this.catalogEnabled && this.catalogUrl) {
        if (!isSafeHttpsUrl(this.catalogUrl)) {
          this.error.catalog_url = this.$t("settings.invalid_catalog_url");
          this.focusElement("catalog_url");
          return false;
        }
      }
      if (this.cveEnabled && this.cveUrl) {
        if (!isSafeHttpsUrl(this.cveUrl)) {
          this.error.cve_url = this.$t("settings.invalid_cve_url");
          this.focusElement("cve_url");
          return false;
        }
      }
      return true;
    },
    async configureModule() {
      if (!this.validateForm()) {
        return;
      }
      this.loading.configureModule = true;
      const taskAction = "configure-module";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.error.configureModule = this.$t("error.generic_error");
          this.loading.configureModule = false;
        },
        validationFailed: (validationErrors) => {
          this.loading.configureModule = false;
          for (const ve of validationErrors || []) {
            if (ve.field === "catalog_url") {
              this.error.catalog_url = this.$t("settings." + ve.error);
              this.focusElement("catalog_url");
            }
            if (ve.field === "cve_url") {
              this.error.cve_url = this.$t("settings." + ve.error);
              this.focusElement("cve_url");
            }
          }
        },
        completed: () => {
          this.loading.configureModule = false;
          this.getConfiguration();
          this.loadOverview({ includeCatalog: true, forceRefresh: true });
        },
      });

      const [err] = await to(
        this.createModuleTaskForApp(this.instanceName, {
          action: taskAction,
          data: {
            catalog_enabled: this.catalogEnabled,
            catalog_url: this.catalogUrl || "",
            cve_enabled: this.cveEnabled,
            cve_url: this.cveUrl || "",
            show_testing_by_default: this.showTestingByDefault,
            auto_pin_on_install: this.autoPinOnInstall,
          },
          extra: {
            title: this.$t("settings.configure_instance", {
              instance: this.instanceName,
            }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        console.error(`error creating task ${taskAction}`, err);
        this.error.configureModule = this.getErrorMessage(err);
        this.loading.configureModule = false;
      }
    },
    async clearAllCaches() {
      this.loading.refreshCache = true;
      const taskAction = "refresh-cache";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: (taskResult, taskContext) => {
          console.error(`${taskContext.action} aborted`, taskResult);
          this.loading.refreshCache = false;
          this.createErrorNotificationForApp(
            taskResult,
            this.$t("error.generic_error")
          );
        },
        completed: () => {
          this.loading.refreshCache = false;
          this.createNotificationForApp({
            title: this.$t("settings.cache_cleared_title"),
            description: this.$t("settings.cache_cleared_description"),
            type: "success",
          });
          this.loadOverview({ includeCatalog: true, forceRefresh: true });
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
        this.loading.refreshCache = false;
        this.createErrorNotificationForApp(
          err,
          this.$t("task.cannot_create_task", { action: taskAction })
        );
      }
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";
</style>
