<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal size="lg" :visible="isShown" @modal-hidden="$emit('hide')">
    <template slot="title">{{
      $t("repositories.browse_forges_title")
    }}</template>
    <template slot="content">
      <p class="br-mb-05 br-muted">
        {{ $t("repositories.browse_forges_desc") }}
      </p>

      <NsEmptyState
        v-if="!forges || forges.length === 0"
        :title="$t('repositories.no_catalog_forges_title')"
      >
        <template slot="description">
          <p>{{ $t("repositories.no_catalog_forges_desc") }}</p>
        </template>
      </NsEmptyState>

      <cv-structured-list v-else condensed>
        <template slot="headings">
          <cv-structured-list-heading>{{
            $t("repositories.col_name")
          }}</cv-structured-list-heading>
          <cv-structured-list-heading>{{
            $t("repositories.col_url")
          }}</cv-structured-list-heading>
          <cv-structured-list-heading>{{
            $t("repositories.col_apps")
          }}</cv-structured-list-heading>
          <cv-structured-list-heading>{{
            $t("repositories.col_cve")
          }}</cv-structured-list-heading>
          <cv-structured-list-heading>{{
            $t("repositories.col_status")
          }}</cv-structured-list-heading>
          <cv-structured-list-heading></cv-structured-list-heading>
        </template>
        <template slot="items">
          <cv-structured-list-item v-for="forge in forges" :key="forge.id">
            <cv-structured-list-data>
              <strong>{{ forge.name }}</strong>
            </cv-structured-list-data>
            <cv-structured-list-data class="br-mono br-break-word">
              {{ forge.url }}
            </cv-structured-list-data>
            <cv-structured-list-data>
              {{ forge.app_count }}
            </cv-structured-list-data>
            <cv-structured-list-data>
              <div v-if="forge.cve" class="br-gap-03">
                <NsTag
                  :kind="forgeCveTagKind(forge.cve)"
                  size="sm"
                  :label="forgeCveLabel(forge.cve)"
                />
                <a
                  v-if="safeUrl(forge.cve.report_url)"
                  :href="forge.cve.report_url"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="br-cve-link"
                >
                  {{ $t("cve.repo_scan_link") }} ↗
                </a>
              </div>
              <span v-else class="br-muted">-</span>
            </cv-structured-list-data>
            <cv-structured-list-data>
              <NsTag
                v-if="forge.configured && forge.enabled"
                kind="green"
                size="sm"
                :label="
                  $t('repositories.configured_as', { name: forge.local_name })
                "
              />
              <NsTag
                v-else-if="forge.configured"
                kind="warm-gray"
                size="sm"
                :label="$t('common.disabled')"
              />
              <NsTag
                v-else
                kind="gray"
                size="sm"
                :label="$t('discover.not_configured')"
              />
            </cv-structured-list-data>
            <cv-structured-list-data>
              <NsButton
                v-if="!forge.configured"
                kind="tertiary"
                size="small"
                :icon="Add20"
                @click="$emit('select-forge', forge)"
              >
                {{ $t("repositories.add_forge_btn") }}
              </NsButton>
            </cv-structured-list-data>
          </cv-structured-list-item>
        </template>
      </cv-structured-list>
    </template>
    <template slot="secondary-button">{{ $t("common.close") }}</template>
  </NsModal>
</template>

<script>
import Add20 from "@carbon/icons-vue/es/add/20";
import { isSafeHttpUrl } from "@/utils/safeUrl";
import { cveTagKind, formatRepoCveLabel } from "@/utils/cveStatus";

export default {
  name: "CommunityForgesModal",
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    forges: {
      type: Array,
      default: () => [],
    },
  },
  data() {
    return {
      Add20,
    };
  },
  methods: {
    safeUrl(url) {
      return isSafeHttpUrl(url);
    },
    forgeCveTagKind(cve) {
      return cveTagKind(cve);
    },
    forgeCveLabel(cve) {
      return formatRepoCveLabel(cve, (k, p) => this.$t(k, p));
    },
  },
};
</script>
