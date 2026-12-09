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
            <h2>{{ $t("discover.title") }}</h2>
            <p class="br-muted">{{ $t("discover.subtitle") }}</p>
          </div>
          <div class="br-page-actions">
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

    <cv-row v-if="actionError">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('error.error')"
          :description="actionError"
          :showCloseButton="true"
          @close="actionError = ''"
          class="br-mb-05"
        />
      </cv-column>
    </cv-row>

    <!-- Mode switcher: Community Catalog vs Configured Repositories -->
    <cv-row class="br-mb-05">
      <cv-column>
        <cv-content-switcher @selected="onModeSelected">
          <cv-content-switcher-button
            owner-id="catalog"
            :selected="activeMode === 'catalog'"
          >
            {{
              $t("discover.tab_catalog", {
                count: catalogApps.length,
              })
            }}
          </cv-content-switcher-button>
          <cv-content-switcher-button
            owner-id="configured"
            :selected="activeMode === 'configured'"
          >
            {{
              $t("discover.tab_configured", {
                count: availableModules.length,
              })
            }}
          </cv-content-switcher-button>
        </cv-content-switcher>
      </cv-column>
    </cv-row>

    <!-- Loading skeleton -->
    <cv-row v-if="overviewLoading && !overview">
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text :paragraph="true" :line-count="10" />
        </cv-tile>
      </cv-column>
    </cv-row>

    <!-- MODE 1: COMMUNITY CATALOG -->
    <template v-else-if="activeMode === 'catalog'">
      <cv-row v-if="catalog && !catalog.enabled">
        <cv-column>
          <cv-tile light>
            <NsEmptyState :title="$t('discover.catalog_disabled_title')">
              <template slot="pictogram">
                <Compass32 />
              </template>
              <template slot="description">
                <p class="br-mb-05">
                  {{ $t("discover.catalog_disabled_desc") }}
                </p>
                <NsButton
                  kind="primary"
                  @click="goToAppPage(instanceName, 'settings')"
                >
                  {{ $t("discover.open_settings") }}
                </NsButton>
              </template>
            </NsEmptyState>
          </cv-tile>
        </cv-column>
      </cv-row>

      <cv-row v-else-if="catalog && catalog.fetch_error">
        <cv-column>
          <NsInlineNotification
            kind="warning"
            :title="$t('discover.catalog_unreachable_title')"
            :description="
              $t('discover.catalog_unreachable_desc', {
                error: catalog.fetch_error,
              })
            "
            :showCloseButton="false"
            class="br-mb-05"
          />
        </cv-column>
      </cv-row>

      <template v-else>
        <!-- Filter toolbar -->
        <cv-row>
          <cv-column>
            <cv-tile light class="br-mb-05">
              <div class="br-toolbar">
                <div class="br-toolbar-grow">
                  <cv-search
                    v-model.trim="searchQuery"
                    :label="$t('discover.search_placeholder')"
                    :placeholder="$t('discover.search_placeholder')"
                    size="lg"
                  />
                </div>
                <div class="br-toolbar-filter">
                  <cv-select
                    v-model="selectedCategory"
                    :label="$t('discover.filter_category')"
                  >
                    <cv-select-option value="">{{
                      $t("discover.all_categories")
                    }}</cv-select-option>
                    <cv-select-option
                      v-for="cat in categoryOptions"
                      :key="cat"
                      :value="cat"
                    >
                      {{ formatCategory(cat) }}
                    </cv-select-option>
                  </cv-select>
                </div>
                <div class="br-toolbar-filter">
                  <cv-select
                    v-model="selectedForge"
                    :label="$t('discover.filter_forge')"
                  >
                    <cv-select-option value="">{{
                      $t("discover.all_forges")
                    }}</cv-select-option>
                    <cv-select-option
                      v-for="forge in catalogForges"
                      :key="forge.id"
                      :value="forge.id"
                    >
                      {{ forge.name }} ({{ forge.app_count }})
                    </cv-select-option>
                  </cv-select>
                </div>
                <div class="br-toolbar-filter">
                  <cv-select
                    v-model="selectedTier"
                    :label="$t('discover.filter_tier')"
                  >
                    <cv-select-option value="">{{
                      $t("discover.all_tiers")
                    }}</cv-select-option>
                    <cv-select-option value="official">{{
                      $t("tier.official")
                    }}</cv-select-option>
                    <cv-select-option value="nethforge">{{
                      $t("tier.nethforge")
                    }}</cv-select-option>
                    <cv-select-option value="community">{{
                      $t("tier.community")
                    }}</cv-select-option>
                  </cv-select>
                </div>
                <div class="br-toolbar-filter">
                  <cv-select v-model="sortBy" :label="$t('discover.sort_by')">
                    <cv-select-option value="quality">{{
                      $t("discover.sort_quality")
                    }}</cv-select-option>
                    <cv-select-option value="name">{{
                      $t("discover.sort_name")
                    }}</cv-select-option>
                    <cv-select-option value="variants">{{
                      $t("discover.sort_variants")
                    }}</cv-select-option>
                  </cv-select>
                </div>
              </div>
              <div class="br-gap-03">
                <cv-checkbox
                  v-model="showTestingOnly"
                  value="showTestingOnly"
                  :label="$t('discover.show_testing_only')"
                />
                <span class="br-muted">
                  {{
                    $t("discover.showing_count", {
                      shown: filteredCatalogApps.length,
                      total: catalogApps.length,
                    })
                  }}
                </span>
              </div>
            </cv-tile>
          </cv-column>
        </cv-row>

        <!-- Empty state -->
        <cv-row v-if="filteredCatalogApps.length === 0">
          <cv-column>
            <cv-tile light>
              <NsEmptyState :title="$t('discover.no_matches_title')">
                <template slot="description">
                  <p>{{ $t("discover.no_matches_desc") }}</p>
                </template>
              </NsEmptyState>
            </cv-tile>
          </cv-column>
        </cv-row>

        <!-- Catalog Cards -->
        <cv-row v-else>
          <cv-column>
            <div class="br-card-grid">
              <div
                v-for="app in filteredCatalogApps"
                :key="app.id"
                class="br-app-card"
              >
                <div>
                  <div class="br-app-card-head">
                    <div class="br-app-logo">
                      <img
                        :src="appLogoUrl(app)"
                        :alt="appDisplayName(app)"
                        loading="lazy"
                        @error="onImgError"
                      />
                    </div>
                    <div class="br-app-title-wrap">
                      <div class="br-app-name">{{ appDisplayName(app) }}</div>
                      <div class="br-app-source">
                        {{ primaryVariant(app).source }}
                      </div>
                    </div>
                  </div>
                  <p class="br-app-desc">{{ appDescription(app) }}</p>
                  <div class="br-tag-row">
                    <NsTag
                      :kind="tierTagKind(primaryVariant(app).kind)"
                      size="sm"
                      :label="tierLabel(primaryVariant(app).kind)"
                    />
                    <NsTag
                      v-if="app.variants.length > 1"
                      kind="purple"
                      size="sm"
                      :label="
                        $t('discover.variants_badge', {
                          count: app.variants.length,
                        })
                      "
                    />
                    <NsTag
                      v-if="primaryVariant(app).stable"
                      kind="green"
                      size="sm"
                      :label="primaryVariant(app).stable"
                    />
                    <NsTag
                      v-else-if="primaryVariant(app).testing"
                      kind="purple"
                      size="sm"
                      :label="primaryVariant(app).testing"
                    />
                    <NsTag
                      v-if="primaryVariant(app).rootfull"
                      kind="red"
                      size="sm"
                      :label="$t('common.rootfull')"
                    />
                    <NsTag
                      v-if="installedCountForCatalogApp(app) > 0"
                      kind="teal"
                      size="sm"
                      :label="
                        $t('discover.installed_badge', {
                          count: installedCountForCatalogApp(app),
                        })
                      "
                    />
                  </div>
                </div>
                <div class="br-card-footer">
                  <span class="br-muted">
                    {{ formatQualityShort(primaryVariant(app)) }}
                  </span>
                  <NsButton
                    kind="tertiary"
                    size="small"
                    :icon="Download20"
                    @click="openCatalogApp(app)"
                  >
                    {{ $t("discover.inspect_and_install") }}
                  </NsButton>
                </div>
              </div>
            </div>
          </cv-column>
        </cv-row>
      </template>
    </template>

    <!-- MODE 2: CONFIGURED REPOSITORIES (ALL AVAILABLE APPS) -->
    <template v-else>
      <cv-row>
        <cv-column>
          <cv-tile light class="br-mb-05">
            <div class="br-toolbar">
              <div class="br-toolbar-grow">
                <cv-search
                  v-model.trim="repoSearchQuery"
                  :label="$t('discover.search_configured_placeholder')"
                  :placeholder="$t('discover.search_configured_placeholder')"
                  size="lg"
                />
              </div>
              <div class="br-toolbar-filter">
                <cv-select
                  v-model="selectedLocalRepo"
                  :label="$t('install.repository_label')"
                >
                  <cv-select-option value="">{{
                    $t("discover.all_configured_repos")
                  }}</cv-select-option>
                  <cv-select-option
                    v-for="repo in enabledRepositories"
                    :key="repo.name"
                    :value="repo.name"
                  >
                    {{ repo.name }} (P:{{ repo.priority }})
                  </cv-select-option>
                </cv-select>
              </div>
            </div>
            <div class="br-muted">
              {{
                $t("discover.showing_count", {
                  shown: filteredAvailableModules.length,
                  total: availableModules.length,
                })
              }}
            </div>
          </cv-tile>
        </cv-column>
      </cv-row>

      <cv-row v-if="filteredAvailableModules.length === 0">
        <cv-column>
          <cv-tile light>
            <NsEmptyState :title="$t('discover.no_matches_title')">
              <template slot="description">
                <p>{{ $t("discover.no_matches_desc") }}</p>
              </template>
            </NsEmptyState>
          </cv-tile>
        </cv-column>
      </cv-row>

      <cv-row v-else>
        <cv-column>
          <div class="br-card-grid">
            <div
              v-for="mod in filteredAvailableModules"
              :key="mod.source"
              class="br-app-card"
            >
              <div>
                <div class="br-app-card-head">
                  <div class="br-app-logo">
                    <img
                      :src="safeModuleLogo(mod)"
                      :alt="mod.name"
                      loading="lazy"
                      @error="onImgError"
                    />
                  </div>
                  <div class="br-app-title-wrap">
                    <div class="br-app-name">{{ mod.name }}</div>
                    <div class="br-app-source">{{ mod.source }}</div>
                  </div>
                </div>
                <p class="br-app-desc">{{ moduleDescription(mod) }}</p>
                <div class="br-tag-row">
                  <NsTag
                    kind="blue"
                    size="sm"
                    :label="`${mod.repository} (P:${mod.priority})`"
                  />
                  <NsTag
                    v-if="mod.repositories && mod.repositories.length > 1"
                    kind="purple"
                    size="sm"
                    :label="
                      $t('discover.multi_repo_badge', {
                        count: mod.repositories.length,
                      })
                    "
                  />
                  <NsTag
                    v-if="mod.versions && mod.versions.length > 0"
                    kind="green"
                    size="sm"
                    :label="mod.versions[0].tag"
                  />
                  <NsTag
                    v-if="mod.rootfull"
                    kind="red"
                    size="sm"
                    :label="$t('common.rootfull')"
                  />
                  <NsTag
                    v-if="mod.installed && mod.installed.length > 0"
                    kind="teal"
                    size="sm"
                    :label="
                      $t('discover.installed_badge', {
                        count: mod.installed.length,
                      })
                    "
                  />
                </div>
              </div>
              <div class="br-card-footer">
                <span class="br-muted">
                  {{
                    $t("discover.versions_count", {
                      count: (mod.all_versions || mod.versions || []).length,
                    })
                  }}
                </span>
                <NsButton
                  kind="primary"
                  size="small"
                  :icon="Download20"
                  @click="
                    openInstallModal(mod, selectedLocalRepo || mod.repository)
                  "
                >
                  {{ $t("discover.install_btn") }}
                </NsButton>
              </div>
            </div>
          </div>
        </cv-column>
      </cv-row>
    </template>

    <!-- Modals -->
    <DiscoverAppModal
      :isShown="showDiscoverModal"
      :app="selectedCatalogApp"
      :forgeMap="forgeMap"
      @hide="showDiscoverModal = false"
      @install-variant="onInstallVariant"
      @enable-forge-and-install="onEnableForgeAndInstall"
      @add-forge-and-install="onAddForgeAndInstall"
    />

    <ConsentAddRepoModal
      :isShown="showConsentModal"
      :forge="pendingForge"
      :testingDefault="pendingTestingDefault"
      @hide="showConsentModal = false"
      @added="onForgeAdded"
    />

    <InstallSubversionModal
      :isShown="showInstallModal"
      :app="installApp"
      :initialRepo="installInitialRepo"
      :nodes="clusterNodes"
      :subscriptionIsActive="subscriptionIsActive"
      :autoPinDefault="autoPinDefault"
      @hide="showInstallModal = false"
      @installed="onAppInstalled"
    />
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import Renew20 from "@carbon/icons-vue/es/renew/20";
import Download20 from "@carbon/icons-vue/es/download/20";
import Compass32 from "@carbon/icons-vue/es/compass/32";
import { mapState } from "vuex";
import { PageTitleService, UtilService } from "@nethserver/ns8-ui-lib";
import AppRoutingMixin from "@/mixins/appRouting";
import OverviewLoaderMixin from "@/mixins/overviewLoader";
import DiscoverAppModal from "@/components/DiscoverAppModal.vue";
import ConsentAddRepoModal from "@/components/ConsentAddRepoModal.vue";
import InstallSubversionModal from "@/components/InstallSubversionModal.vue";
import { isSafeHttpUrl } from "@/utils/safeUrl";

export default {
  name: "Discover",
  components: {
    Compass32,
    DiscoverAppModal,
    ConsentAddRepoModal,
    InstallSubversionModal,
  },
  mixins: [AppRoutingMixin, UtilService, PageTitleService, OverviewLoaderMixin],
  pageTitle() {
    return this.$t("discover.title") + " - " + this.appName;
  },
  data() {
    return {
      Renew20,
      Download20,
      q: {
        page: "discover",
      },
      urlCheckInterval: null,
      activeMode: "catalog",
      searchQuery: "",
      selectedCategory: "",
      selectedForge: "",
      selectedTier: "",
      sortBy: "quality",
      showTestingOnly: false,
      repoSearchQuery: "",
      selectedLocalRepo: "",
      actionError: "",
      showDiscoverModal: false,
      selectedCatalogApp: null,
      showConsentModal: false,
      pendingForge: null,
      pendingTestingDefault: false,
      showInstallModal: false,
      installApp: null,
      installInitialRepo: "",
    };
  },
  computed: {
    ...mapState(["appName"]),
    catalog() {
      return (this.overview && this.overview.catalog) || null;
    },
    catalogForges() {
      return (this.catalog && this.catalog.forges) || [];
    },
    forgeMap() {
      const map = {};
      for (const f of this.catalogForges) {
        map[f.id] = f;
      }
      return map;
    },
    catalogApps() {
      return (this.catalog && this.catalog.apps) || [];
    },
    availableModules() {
      return (this.overview && this.overview.available_modules) || [];
    },
    enabledRepositories() {
      const repos = (this.overview && this.overview.repositories) || [];
      return repos.filter((r) => r.status);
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
    categoryOptions() {
      const set = new Set();
      for (const app of this.catalogApps) {
        for (const c of app.categories || []) {
          set.add(c);
        }
      }
      return Array.from(set).sort();
    },
    filteredCatalogApps() {
      const q = this.searchQuery.toLowerCase();
      const filtered = this.catalogApps.filter((app) => {
        const variants = app.variants || [];
        if (variants.length === 0) {
          return false;
        }
        if (
          !this.showTestingOnly &&
          variants.every((v) => Boolean(v.testing_only))
        ) {
          return false;
        }
        if (
          this.selectedCategory &&
          !(app.categories || []).includes(this.selectedCategory)
        ) {
          return false;
        }
        if (
          this.selectedForge &&
          !variants.some((v) => (v.forges || []).includes(this.selectedForge))
        ) {
          return false;
        }
        if (
          this.selectedTier &&
          !variants.some((v) => v.kind === this.selectedTier)
        ) {
          return false;
        }
        if (q) {
          const hay = [
            this.appDisplayName(app),
            app.id,
            ...(app.categories || []),
            ...variants.map((v) => v.name || ""),
            ...variants.map((v) => v.source || ""),
            ...variants.map((v) => v.developer || ""),
            ...variants.map((v) => (v.description && v.description.en) || ""),
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) {
            return false;
          }
        }
        return true;
      });

      const sorted = [...filtered];
      if (this.sortBy === "name") {
        sorted.sort((a, b) =>
          this.appDisplayName(a).localeCompare(this.appDisplayName(b))
        );
      } else if (this.sortBy === "variants") {
        sorted.sort(
          (a, b) =>
            b.variants.length - a.variants.length ||
            this.appDisplayName(a).localeCompare(this.appDisplayName(b))
        );
      } else {
        sorted.sort((a, b) => {
          const scoreA = this.qualityScore(this.primaryVariant(a));
          const scoreB = this.qualityScore(this.primaryVariant(b));
          return (
            scoreB - scoreA ||
            Number(b.official) - Number(a.official) ||
            this.appDisplayName(a).localeCompare(this.appDisplayName(b))
          );
        });
      }
      return sorted;
    },
    filteredAvailableModules() {
      const q = this.repoSearchQuery.toLowerCase();
      return this.availableModules.filter((mod) => {
        if (
          this.selectedLocalRepo &&
          !(mod.repositories || []).some(
            (r) => r.name === this.selectedLocalRepo
          )
        ) {
          return false;
        }
        if (q) {
          const hay = [
            mod.name,
            mod.id,
            mod.source,
            mod.repository,
            (mod.description && mod.description.en) || "",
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
  watch: {
    overview(newVal) {
      if (
        newVal &&
        newVal.config &&
        typeof newVal.config.show_testing_by_default === "boolean" &&
        !this._testingPrefInitialized
      ) {
        this._testingPrefInitialized = true;
        this.showTestingOnly = newVal.config.show_testing_by_default;
      }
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
    this._testingPrefInitialized = false;
    if (!this.overview) {
      this.loadOverview({ includeCatalog: true, forceRefresh: false });
    } else if (this.overview.config) {
      this._testingPrefInitialized = true;
      this.showTestingOnly = Boolean(
        this.overview.config.show_testing_by_default
      );
    }
  },
  methods: {
    onModeSelected(mode) {
      this.activeMode = mode;
    },
    refreshAll() {
      this.loadOverview({ includeCatalog: true, forceRefresh: true });
    },
    primaryVariant(app) {
      return (app && app.variants && app.variants[0]) || {};
    },
    appDisplayName(app) {
      if (!app) {
        return "";
      }
      const pv = this.primaryVariant(app);
      return String(app.name || pv.name || app.id || "");
    },
    appLogoUrl(app) {
      const pv = this.primaryVariant(app);
      const url = pv.logo || app.logo || "";
      return isSafeHttpUrl(url)
        ? url
        : require("@/assets/module_default_logo.png");
    },
    safeModuleLogo(mod) {
      return isSafeHttpUrl(mod.logo)
        ? mod.logo
        : require("@/assets/module_default_logo.png");
    },
    onImgError(evt) {
      if (evt && evt.target) {
        evt.target.src = require("@/assets/module_default_logo.png");
      }
    },
    appDescription(app) {
      const pv = this.primaryVariant(app);
      const desc = pv.description || {};
      const lang = this.$i18n ? this.$i18n.locale : "en";
      return desc[lang] || desc.en || Object.values(desc)[0] || "";
    },
    moduleDescription(mod) {
      const desc = mod.description || {};
      const lang = this.$i18n ? this.$i18n.locale : "en";
      return desc[lang] || desc.en || Object.values(desc)[0] || "";
    },
    formatCategory(cat) {
      return cat.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
    },
    tierTagKind(kind) {
      if (kind === "official") {
        return "green";
      }
      if (kind === "nethforge") {
        return "cyan";
      }
      return "blue";
    },
    tierLabel(kind) {
      if (kind === "official") {
        return this.$t("tier.official");
      }
      if (kind === "nethforge") {
        return this.$t("tier.nethforge");
      }
      return this.$t("tier.community");
    },
    qualityScore(variant) {
      const checks = (variant && variant.checks) || {};
      return Object.values(checks).filter(Boolean).length;
    },
    formatQualityShort(variant) {
      const checks = (variant && variant.checks) || {};
      const total = Object.keys(checks).length;
      if (!total) {
        return "";
      }
      const passed = Object.values(checks).filter(Boolean).length;
      return this.$t("discover.quality_score", { passed, total });
    },
    installedCountForCatalogApp(app) {
      return (app.variants || []).reduce(
        (acc, v) => acc + ((v.installed && v.installed.length) || 0),
        0
      );
    },
    openCatalogApp(app) {
      this.selectedCatalogApp = app;
      this.showDiscoverModal = true;
    },
    buildSyntheticInstallApp(catalogApp, variant, repoName) {
      const versions = [];
      if (variant.stable) {
        versions.push({
          tag: variant.stable,
          testing: false,
          rootfull: Boolean(variant.rootfull),
          labels: {
            "org.nethserver.min-core": variant.min_core || "",
            "org.nethserver.rootfull": variant.rootfull ? "1" : "0",
          },
        });
      }
      if (variant.testing && variant.testing !== variant.stable) {
        versions.push({
          tag: variant.testing,
          testing: true,
          rootfull: Boolean(variant.rootfull),
          labels: {
            "org.nethserver.min-core": variant.min_core || "",
            "org.nethserver.rootfull": variant.rootfull ? "1" : "0",
          },
        });
      }
      return {
        id: catalogApp.id,
        name: this.appDisplayName(catalogApp),
        source: variant.source,
        rootfull: Boolean(variant.rootfull),
        installed: variant.installed || [],
        repositories: [
          {
            name: repoName,
            priority: 50,
            testing: Boolean(variant.testing_only),
            versions,
            all_versions: versions,
          },
        ],
      };
    },
    launchInstallForSource(source, repoName, fallback) {
      const match = this.availableModules.find((m) => m.source === source);
      if (match) {
        this.openInstallModal(match, repoName || match.repository);
      } else if (fallback) {
        this.openInstallModal(fallback, repoName);
      } else {
        this.actionError = this.$t("discover.app_not_found_after_repo_add", {
          source,
        });
      }
    },
    openInstallModal(mod, initialRepo) {
      this.installApp = mod;
      this.installInitialRepo = initialRepo || mod.repository || "";
      this.showInstallModal = true;
    },
    onInstallVariant({ app, variant, repoName }) {
      this.showDiscoverModal = false;
      const fallback = this.buildSyntheticInstallApp(app, variant, repoName);
      this.launchInstallForSource(variant.source, repoName, fallback);
    },
    async onEnableForgeAndInstall({ app, variant, forge }) {
      this.showDiscoverModal = false;
      this.actionError = "";
      const taskAction = "alter-repository";
      const eventId = this.getUuid();
      const repoName = forge.local_name;

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: () => {
          this.actionError = this.$t("error.generic_error");
        },
        completed: async () => {
          const fallback = this.buildSyntheticInstallApp(
            app,
            variant,
            repoName
          );
          await this.loadOverview({ includeCatalog: true, forceRefresh: true });
          this.launchInstallForSource(variant.source, repoName, fallback);
        },
      });

      const [err] = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: {
            name: repoName,
            status: true,
            testing: Boolean(forge.testing || variant.testing_only),
          },
          extra: {
            title: this.$t("repositories.edit_task_title", { name: repoName }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.actionError = this.getErrorMessage(err);
      }
    },
    onAddForgeAndInstall({ app, variant, forge }) {
      this.showDiscoverModal = false;
      this.pendingForge = forge;
      this.pendingTestingDefault = Boolean(variant.testing_only);
      this._pendingCatalogContext = { app, variant };
      this.showConsentModal = true;
    },
    async onForgeAdded({ name }) {
      const ctx = this._pendingCatalogContext;
      this._pendingCatalogContext = null;
      await this.loadOverview({ includeCatalog: true, forceRefresh: true });
      if (ctx) {
        const { app, variant } = ctx;
        const fallback = this.buildSyntheticInstallApp(app, variant, name);
        this.launchInstallForSource(variant.source, name, fallback);
      }
    },
    onAppInstalled() {
      this.loadOverview({ includeCatalog: true, forceRefresh: true });
    },
  },
};
</script>
