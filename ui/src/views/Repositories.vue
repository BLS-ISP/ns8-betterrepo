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
            <h2>{{ $t("repositories.title") }}</h2>
            <p class="br-muted">{{ $t("repositories.subtitle") }}</p>
          </div>
          <div class="br-page-actions">
            <NsButton kind="primary" :icon="Add20" @click="showAddModal = true">
              {{ $t("repositories.add_custom") }}
            </NsButton>
            <NsButton
              kind="tertiary"
              :icon="Compass20"
              @click="showForgesModal = true"
            >
              {{ $t("repositories.browse_forges_btn") }}
            </NsButton>
            <NsButton
              kind="secondary"
              :icon="Renew20"
              :loading="overviewLoading || loading.clearCache"
              :disabled="overviewLoading || loading.clearCache"
              @click="refreshRepositoriesCache"
            >
              {{ $t("repositories.refresh_cache") }}
            </NsButton>
          </div>
        </div>
      </cv-column>
    </cv-row>

    <cv-row>
      <cv-column>
        <NsInlineNotification
          kind="info"
          :title="$t('repositories.priority_info_title')"
          :description="$t('repositories.priority_info_desc')"
          :showCloseButton="false"
          class="br-mb-05"
        />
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

    <cv-row v-if="error.remove">
      <cv-column>
        <NsInlineNotification
          kind="error"
          :title="$t('action.remove-repository')"
          :description="error.remove"
          :showCloseButton="true"
          @close="error.remove = ''"
          class="br-mb-05"
        />
      </cv-column>
    </cv-row>

    <cv-row>
      <cv-column>
        <cv-tile light>
          <cv-skeleton-text
            v-if="overviewLoading && !overview"
            :paragraph="true"
            :line-count="8"
          />
          <NsEmptyState
            v-else-if="repositories.length === 0"
            :title="$t('repositories.empty_title')"
          >
            <template slot="description">
              <p>{{ $t("repositories.empty_desc") }}</p>
            </template>
          </NsEmptyState>
          <cv-structured-list v-else>
            <template slot="headings">
              <cv-structured-list-heading>{{
                $t("repositories.col_priority")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("repositories.col_name")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("repositories.col_url")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("repositories.col_status")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("repositories.col_apps")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading v-if="cveEnabled">{{
                $t("repositories.col_cve")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("common.actions")
              }}</cv-structured-list-heading>
            </template>
            <template slot="items">
              <cv-structured-list-item
                v-for="repo in repositories"
                :key="repo.name"
              >
                <cv-structured-list-data>
                  <div class="br-gap-03">
                    <NsTag
                      :kind="priorityTagKind(repo)"
                      size="sm"
                      :label="`P:${repo.priority}`"
                    />
                    <NsTag
                      v-if="repo.has_custom_priority"
                      kind="magenta"
                      size="sm"
                      :label="$t('repositories.custom_priority')"
                    />
                  </div>
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <div>
                    <strong>{{ repo.name }}</strong>
                  </div>
                  <div class="br-mt-04">
                    <NsTag
                      :kind="tierTagKind(repo.tier)"
                      size="sm"
                      :label="tierLabel(repo.tier)"
                    />
                  </div>
                </cv-structured-list-data>
                <cv-structured-list-data class="br-mono br-break-word">
                  {{ repo.url }}
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <div class="br-gap-03">
                    <NsTag
                      :kind="repo.status ? 'green' : 'gray'"
                      size="sm"
                      :label="
                        repo.status
                          ? $t('common.enabled')
                          : $t('common.disabled')
                      "
                    />
                    <NsTag
                      v-if="repo.testing"
                      kind="purple"
                      size="sm"
                      :label="$t('common.testing')"
                    />
                  </div>
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <NsTag
                    v-if="repo.fetch_error"
                    kind="red"
                    size="sm"
                    :label="$t('repositories.unreachable')"
                  />
                  <span v-else-if="repo.status">{{ repo.app_count }}</span>
                  <span v-else class="br-muted">-</span>
                </cv-structured-list-data>
                <cv-structured-list-data v-if="cveEnabled">
                  <div v-if="repo.cve" class="br-gap-03">
                    <NsTag
                      :kind="repoCveTagKind(repo.cve)"
                      size="sm"
                      :label="repoCveLabel(repo.cve)"
                    />
                    <a
                      v-if="safeUrl(repo.cve.report_url)"
                      :href="repo.cve.report_url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="br-cve-link"
                    >
                      {{ $t("cve.repo_scan_link") }} ↗
                    </a>
                  </div>
                  <div v-if="repo.cve" class="br-muted br-mt-04">
                    {{
                      $t("cve.repo_coverage", {
                        scanned:
                          (repo.cve.apps_scanned || 0) +
                          (repo.cve.apps_partial || 0),
                        total: repo.cve.apps_total || 0,
                      })
                    }}
                  </div>
                  <span v-else class="br-muted">{{
                    $t("cve.not_indexed")
                  }}</span>
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <div class="br-gap-03">
                    <NsButton
                      kind="ghost"
                      size="small"
                      :icon="Edit20"
                      @click="openEditRepo(repo)"
                    >
                      {{ $t("common.edit") }}
                    </NsButton>
                    <NsButton
                      v-if="!isProtectedRepo(repo)"
                      kind="danger--ghost"
                      size="small"
                      :icon="TrashCan20"
                      @click="confirmDeleteRepo(repo)"
                    >
                      {{ $t("common.delete") }}
                    </NsButton>
                  </div>
                </cv-structured-list-data>
              </cv-structured-list-item>
            </template>
          </cv-structured-list>
        </cv-tile>
      </cv-column>
    </cv-row>

    <AddRepositoryModal
      :isShown="showAddModal"
      @hide="showAddModal = false"
      @added="onRepoChanged"
    />

    <EditRepositoryModal
      :isShown="showEditModal"
      :repo="selectedRepo"
      @hide="showEditModal = false"
      @saved="onRepoChanged"
    />

    <CommunityForgesModal
      :isShown="showForgesModal"
      :forges="catalogForges"
      @hide="showForgesModal = false"
      @select-forge="onSelectCommunityForge"
    />

    <ConsentAddRepoModal
      :isShown="showConsentModal"
      :forge="selectedForge"
      @hide="showConsentModal = false"
      @added="onRepoChanged"
    />

    <NsDangerDeleteModal
      :isShown="showDeleteModal"
      :name="repoToDelete ? repoToDelete.name : ''"
      :title="
        $t('repositories.delete_modal_title', {
          name: repoToDelete ? repoToDelete.name : '',
        })
      "
      :warning="$t('repositories.delete_modal_warning')"
      :description="
        $t('repositories.delete_modal_desc', {
          name: repoToDelete ? repoToDelete.name : '',
        })
      "
      :typeToConfirm="
        $t('repositories.delete_type_confirm', {
          name: repoToDelete ? repoToDelete.name : '',
        })
      "
      :cancelLabel="$t('common.cancel')"
      :deleteLabel="$t('common.delete')"
      :loading="loading.remove"
      :isErrorShown="Boolean(error.remove)"
      :errorTitle="$t('action.remove-repository')"
      :errorDescription="error.remove"
      @hide="showDeleteModal = false"
      @confirmDelete="deleteRepository"
    />
  </cv-grid>
</template>

<script>
import to from "await-to-js";
import Add20 from "@carbon/icons-vue/es/add/20";
import Compass20 from "@carbon/icons-vue/es/compass/20";
import Renew20 from "@carbon/icons-vue/es/renew/20";
import Edit20 from "@carbon/icons-vue/es/edit/20";
import TrashCan20 from "@carbon/icons-vue/es/trash-can/20";
import { mapState } from "vuex";
import { PageTitleService, UtilService } from "@nethserver/ns8-ui-lib";
import AppRoutingMixin from "@/mixins/appRouting";
import OverviewLoaderMixin from "@/mixins/overviewLoader";
import AddRepositoryModal from "@/components/AddRepositoryModal.vue";
import EditRepositoryModal from "@/components/EditRepositoryModal.vue";
import CommunityForgesModal from "@/components/CommunityForgesModal.vue";
import ConsentAddRepoModal from "@/components/ConsentAddRepoModal.vue";
import { isSafeHttpUrl } from "@/utils/safeUrl";
import { cveTagKind, formatRepoCveLabel } from "@/utils/cveStatus";

export default {
  name: "Repositories",
  components: {
    AddRepositoryModal,
    EditRepositoryModal,
    CommunityForgesModal,
    ConsentAddRepoModal,
  },
  mixins: [AppRoutingMixin, UtilService, PageTitleService, OverviewLoaderMixin],
  pageTitle() {
    return this.$t("repositories.title") + " - " + this.appName;
  },
  data() {
    return {
      Add20,
      Compass20,
      Renew20,
      Edit20,
      TrashCan20,
      q: {
        page: "repositories",
      },
      urlCheckInterval: null,
      showAddModal: false,
      showEditModal: false,
      showForgesModal: false,
      showConsentModal: false,
      showDeleteModal: false,
      selectedRepo: null,
      selectedForge: null,
      repoToDelete: null,
      loading: {
        clearCache: false,
        remove: false,
      },
      error: {
        remove: "",
      },
    };
  },
  computed: {
    ...mapState(["appName"]),
    repositories() {
      return (this.overview && this.overview.repositories) || [];
    },
    catalogForges() {
      return (
        (this.overview &&
          this.overview.catalog &&
          this.overview.catalog.forges) ||
        []
      );
    },
    cveEnabled() {
      const meta = this.overview && this.overview.cve;
      return Boolean(!meta || meta.enabled !== false);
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
    isProtectedRepo(repo) {
      return repo.name === "default" || repo.name === "subscription";
    },
    safeUrl(url) {
      return isSafeHttpUrl(url);
    },
    repoCveTagKind(repoCve) {
      return cveTagKind(repoCve);
    },
    repoCveLabel(repoCve) {
      return formatRepoCveLabel(repoCve, (k, p) => this.$t(k, p));
    },
    tierTagKind(tier) {
      if (tier === "official") {
        return "green";
      }
      if (tier === "nethforge") {
        return "cyan";
      }
      return "blue";
    },
    tierLabel(tier) {
      if (tier === "official") {
        return this.$t("tier.official");
      }
      if (tier === "nethforge") {
        return this.$t("tier.nethforge");
      }
      return this.$t("tier.community");
    },
    priorityTagKind(repo) {
      if (repo.priority >= 100) {
        return "green";
      }
      if (repo.priority >= 80) {
        return "cyan";
      }
      return "blue";
    },
    openEditRepo(repo) {
      this.selectedRepo = repo;
      this.showEditModal = true;
    },
    onSelectCommunityForge(forge) {
      this.showForgesModal = false;
      this.selectedForge = forge;
      this.showConsentModal = true;
    },
    confirmDeleteRepo(repo) {
      this.error.remove = "";
      this.repoToDelete = repo;
      this.showDeleteModal = true;
    },
    async deleteRepository() {
      if (!this.repoToDelete || this.loading.remove) {
        return;
      }
      this.loading.remove = true;
      this.error.remove = "";
      const repoName = this.repoToDelete.name;
      const taskAction = "remove-repository";
      const eventId = this.getUuid();

      const cleanup = this.registerCoreTaskListeners(taskAction, eventId, {
        aborted: () => {
          this.loading.remove = false;
          this.error.remove = this.$t("error.generic_error");
        },
        completed: () => {
          this.loading.remove = false;
          this.showDeleteModal = false;
          this.repoToDelete = null;
          this.onRepoChanged();
        },
      });

      const [err] = await to(
        this.createClusterTaskForApp({
          action: taskAction,
          data: {
            name: repoName,
          },
          extra: {
            title: this.$t("repositories.delete_task_title", {
              name: repoName,
            }),
            description: this.$t("common.processing"),
            eventId,
          },
        })
      );

      if (err) {
        cleanup();
        this.loading.remove = false;
        this.error.remove = this.getErrorMessage(err);
      }
    },
    onRepoChanged() {
      this.loadOverview({ includeCatalog: true, forceRefresh: true });
    },
    async refreshRepositoriesCache() {
      this.loading.clearCache = true;
      await Promise.all([
        this.runHiddenModuleTask("refresh-cache"),
        this.runHiddenClusterTask("clean-repositories-cache"),
      ]);
      this.loading.clearCache = false;
      this.loadOverview({ includeCatalog: true, forceRefresh: true });
    },
    runHiddenModuleTask(action) {
      return new Promise((resolve) => {
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(action, eventId, {
          aborted: () => resolve(),
          completed: () => resolve(),
        });
        this.createModuleTaskForApp(this.instanceName, {
          action,
          extra: {
            title: this.$t("action." + action),
            isNotificationHidden: true,
            eventId,
          },
        }).catch(() => {
          cleanup();
          resolve();
        });
      });
    },
    runHiddenClusterTask(action) {
      return new Promise((resolve) => {
        const eventId = this.getUuid();
        const cleanup = this.registerCoreTaskListeners(action, eventId, {
          aborted: () => resolve(),
          completed: () => resolve(),
        });
        this.createClusterTaskForApp({
          action,
          extra: {
            title: this.$t("action." + action),
            isNotificationHidden: true,
            eventId,
          },
        }).catch(() => {
          cleanup();
          resolve();
        });
      });
    },
  },
};
</script>
