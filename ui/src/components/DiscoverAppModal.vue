<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <NsModal
    size="lg"
    :visible="isShown"
    :primary-button-disabled="!canAct"
    @modal-hidden="$emit('hide')"
    @primary-click="onPrimaryAction"
  >
    <template slot="title">
      {{ displayAppName }}
    </template>
    <template slot="content">
      <div v-if="app && currentVariant">
        <!-- Header with logo and variant picker -->
        <div class="br-app-card-head">
          <div class="br-app-logo">
            <img
              :src="safeLogoUrl"
              :alt="displayAppName"
              @error="onLogoError"
            />
          </div>
          <div class="br-app-title-wrap">
            <div class="br-app-name">{{ displayAppName }}</div>
            <div class="br-app-source">{{ currentVariant.source }}</div>
            <div class="br-tag-row br-mt-04">
              <NsTag
                :kind="tierTagKind(currentVariant.kind)"
                size="sm"
                :label="tierLabel(currentVariant.kind)"
              />
              <NsTag
                v-if="currentVariant.stable"
                kind="green"
                size="sm"
                :label="
                  $t('discover.stable_version', {
                    version: currentVariant.stable,
                  })
                "
              />
              <NsTag
                v-if="currentVariant.testing"
                kind="purple"
                size="sm"
                :label="
                  $t('discover.testing_version', {
                    version: currentVariant.testing,
                  })
                "
              />
              <NsTag
                v-if="currentVariant.rootfull"
                kind="red"
                size="sm"
                :label="$t('common.rootfull')"
              />
              <NsTag
                v-if="currentVariant.archived"
                kind="gray"
                size="sm"
                :label="$t('discover.archived')"
              />
              <NsTag
                v-if="qualitySummary.total > 0"
                :kind="qualityTagKind"
                size="sm"
                :label="
                  $t('discover.quality_score', {
                    passed: qualitySummary.passed,
                    total: qualitySummary.total,
                  })
                "
              />
            </div>
          </div>
        </div>

        <!-- Variant switcher when multiple forges provide this app -->
        <div v-if="app.variants && app.variants.length > 1" class="br-mb-05">
          <cv-select
            v-model="selectedVariantIndex"
            :label="$t('discover.select_variant')"
          >
            <cv-select-option
              v-for="(v, idx) in app.variants"
              :key="v.source + '-' + idx"
              :value="String(idx)"
            >
              {{ formatVariantOption(v) }}
            </cv-select-option>
          </cv-select>
        </div>

        <!-- Warnings (never hard-block rootfull!) -->
        <NsInlineNotification
          v-if="currentVariant.rootfull"
          kind="warning"
          :title="
            currentVariant.subscription_rootfull_warning
              ? $t('install.rootfull_subscription_warning_title')
              : $t('install.rootfull_warning_title')
          "
          :description="
            currentVariant.subscription_rootfull_warning
              ? $t('install.rootfull_subscription_warning_desc')
              : $t('install.rootfull_warning_desc')
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-if="!currentVariant.min_core_ok"
          kind="warning"
          :title="$t('discover.min_core_warning_title')"
          :description="
            $t('discover.min_core_warning_desc', {
              minCore: currentVariant.min_core,
            })
          "
          :showCloseButton="false"
          class="br-mb-05"
        />

        <p class="br-mb-05">{{ variantDescription }}</p>

        <!-- Forges / Repository status -->
        <div class="br-mb-05">
          <h6 class="br-mb-03">{{ $t("discover.available_in_forges") }}</h6>
          <div class="br-gap-03">
            <NsTag
              v-for="forge in variantForges"
              :key="forge.id"
              :kind="
                forge.configured && forge.enabled
                  ? 'green'
                  : forge.configured
                  ? 'warm-gray'
                  : 'blue'
              "
              size="sm"
              :label="formatForgeBadge(forge)"
            />
          </div>
        </div>

        <!-- Installed instances for this variant -->
        <div
          v-if="currentVariant.installed && currentVariant.installed.length > 0"
          class="br-mb-05"
        >
          <h6 class="br-mb-03">{{ $t("discover.installed_instances") }}</h6>
          <div class="br-gap-03">
            <NsTag
              v-for="inst in currentVariant.installed"
              :key="inst.id"
              kind="teal"
              size="sm"
              :label="`${inst.id} (${inst.version})`"
            />
          </div>
        </div>

        <!-- Permissions table (PR #1395 aligned) -->
        <div class="br-mb-05">
          <h6 class="br-mb-03">{{ $t("permissions.title") }}</h6>
          <p v-if="variantPermissions.length === 0" class="br-muted">
            {{ $t("permissions.none") }}
          </p>
          <cv-structured-list v-else condensed>
            <template slot="headings">
              <cv-structured-list-heading>{{
                $t("permissions.target_col")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("permissions.permission_col")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("permissions.raw_col")
              }}</cv-structured-list-heading>
            </template>
            <template slot="items">
              <cv-structured-list-item
                v-for="perm in variantPermissions"
                :key="perm.raw"
              >
                <cv-structured-list-data>{{
                  perm.target
                }}</cv-structured-list-data>
                <cv-structured-list-data>{{
                  perm.description
                }}</cv-structured-list-data>
                <cv-structured-list-data class="br-mono">{{
                  perm.raw
                }}</cv-structured-list-data>
              </cv-structured-list-item>
            </template>
          </cv-structured-list>
        </div>

        <!-- Quality checklist -->
        <div v-if="checkEntries.length > 0" class="br-mb-05">
          <h6 class="br-mb-03">{{ $t("discover.quality_checks") }}</h6>
          <div class="br-checks-grid">
            <div
              v-for="chk in checkEntries"
              :key="chk.key"
              class="br-check-item"
            >
              <CheckmarkFilled16 v-if="chk.ok" class="br-check-pass" />
              <CloseFilled16 v-else class="br-check-fail" />
              <span>{{ chk.label }}</span>
            </div>
          </div>
        </div>

        <!-- Screenshots -->
        <div v-if="safeScreenshots.length > 0" class="br-mb-05">
          <h6 class="br-mb-03">{{ $t("discover.screenshots") }}</h6>
          <div class="br-screenshots">
            <a
              v-for="(shot, sIdx) in safeScreenshots"
              :key="sIdx"
              :href="shot"
              target="_blank"
              rel="noopener noreferrer"
              class="br-shot-link"
            >
              <img :src="shot" :alt="`${app.name} screenshot ${sIdx + 1}`" />
            </a>
          </div>
        </div>

        <!-- Links -->
        <div v-if="safeLinks.length > 0" class="br-gap-03">
          <cv-link
            v-for="link in safeLinks"
            :key="link.label"
            :href="link.url"
            target="_blank"
            rel="noopener noreferrer"
          >
            {{ link.label }}
          </cv-link>
        </div>
      </div>
    </template>
    <template slot="secondary-button">{{ $t("common.close") }}</template>
    <template slot="primary-button">{{ primaryButtonLabel }}</template>
  </NsModal>
</template>

<script>
import CheckmarkFilled16 from "@carbon/icons-vue/es/checkmark--filled/16";
import CloseFilled16 from "@carbon/icons-vue/es/close--filled/16";
import AppPermissionsMixin from "@/mixins/appPermissions";
import { isSafeHttpUrl } from "@/utils/safeUrl";

export default {
  name: "DiscoverAppModal",
  components: {
    CheckmarkFilled16,
    CloseFilled16,
  },
  mixins: [AppPermissionsMixin],
  props: {
    isShown: {
      type: Boolean,
      default: false,
    },
    app: {
      type: Object,
      default: null,
    },
    forgeMap: {
      type: Object,
      default: () => ({}),
    },
  },
  data() {
    return {
      selectedVariantIndex: "0",
      logoFallback: false,
    };
  },
  computed: {
    currentVariant() {
      if (!this.app || !Array.isArray(this.app.variants)) {
        return null;
      }
      const idx = parseInt(this.selectedVariantIndex, 10) || 0;
      return this.app.variants[idx] || this.app.variants[0] || null;
    },
    displayAppName() {
      if (!this.app) {
        return "";
      }
      return String(
        (this.currentVariant && this.currentVariant.name) ||
          this.app.name ||
          this.app.id ||
          ""
      );
    },
    safeLogoUrl() {
      if (this.logoFallback) {
        return require("@/assets/module_default_logo.png");
      }
      const url =
        (this.currentVariant && this.currentVariant.logo) ||
        (this.app && this.app.logo) ||
        "";
      return isSafeHttpUrl(url)
        ? url
        : require("@/assets/module_default_logo.png");
    },
    variantDescription() {
      if (!this.currentVariant) {
        return "";
      }
      const desc = this.currentVariant.description || {};
      const lang = this.$i18n ? this.$i18n.locale : "en";
      return desc[lang] || desc.en || Object.values(desc)[0] || "";
    },
    variantForges() {
      if (!this.currentVariant) {
        return [];
      }
      return (this.currentVariant.forges || [])
        .map((fid) => this.forgeMap[fid])
        .filter(Boolean);
    },
    activeConfiguredForge() {
      return this.variantForges.find((f) => f.configured && f.enabled) || null;
    },
    disabledConfiguredForge() {
      return this.variantForges.find((f) => f.configured && !f.enabled) || null;
    },
    primaryUnconfiguredForge() {
      return this.variantForges.find((f) => !f.configured) || null;
    },
    variantPermissions() {
      if (!this.currentVariant) {
        return [];
      }
      const tech = this.currentVariant.tech || {};
      return this.resolveAppPermissions(
        Boolean(this.currentVariant.rootfull),
        tech.authorizations || []
      );
    },
    checkEntries() {
      const checks = (this.currentVariant && this.currentVariant.checks) || {};
      return Object.entries(checks).map(([key, val]) => ({
        key,
        ok: Boolean(val),
        label: this.$te(`discover.checks.${key}`)
          ? this.$t(`discover.checks.${key}`)
          : key.replace(/_/g, " "),
      }));
    },
    qualitySummary() {
      const total = this.checkEntries.length;
      const passed = this.checkEntries.filter((c) => c.ok).length;
      return { passed, total };
    },
    qualityTagKind() {
      if (this.qualitySummary.total === 0) {
        return "gray";
      }
      const ratio = this.qualitySummary.passed / this.qualitySummary.total;
      if (ratio >= 0.85) {
        return "green";
      }
      if (ratio >= 0.6) {
        return "blue";
      }
      return "warm-gray";
    },
    safeScreenshots() {
      const shots =
        (this.currentVariant && this.currentVariant.screenshots) || [];
      return shots.filter((s) => isSafeHttpUrl(s));
    },
    safeLinks() {
      const docs = (this.currentVariant && this.currentVariant.docs) || {};
      const out = [];
      if (isSafeHttpUrl(docs.documentation_url)) {
        out.push({
          label: this.$t("discover.documentation"),
          url: docs.documentation_url,
        });
      }
      if (isSafeHttpUrl(docs.code_url)) {
        out.push({
          label: this.$t("discover.source_code"),
          url: docs.code_url,
        });
      }
      if (isSafeHttpUrl(docs.bug_url)) {
        out.push({
          label: this.$t("discover.bug_tracker"),
          url: docs.bug_url,
        });
      }
      return out;
    },
    canAct() {
      return Boolean(
        this.currentVariant &&
          (this.activeConfiguredForge ||
            this.disabledConfiguredForge ||
            this.primaryUnconfiguredForge)
      );
    },
    primaryButtonLabel() {
      if (this.activeConfiguredForge) {
        return this.$t("discover.install_variant");
      }
      if (this.disabledConfiguredForge) {
        return this.$t("discover.enable_repo_and_install", {
          repo: this.disabledConfiguredForge.local_name,
        });
      }
      if (this.primaryUnconfiguredForge) {
        return this.$t("discover.add_repo_and_install", {
          forge: this.primaryUnconfiguredForge.name,
        });
      }
      return this.$t("discover.install_variant");
    },
  },
  watch: {
    app() {
      this.selectedVariantIndex = "0";
      this.logoFallback = false;
    },
    selectedVariantIndex() {
      this.logoFallback = false;
    },
  },
  methods: {
    onLogoError() {
      this.logoFallback = true;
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
    formatVariantOption(v) {
      const ver = v.stable || v.testing || "-";
      const parts = [v.developer, `(${ver})`, v.source];
      return parts.join(" ");
    },
    formatForgeBadge(forge) {
      if (forge.configured && forge.enabled) {
        return `${forge.local_name} (${this.$t("common.enabled")})`;
      }
      if (forge.configured) {
        return `${forge.local_name} (${this.$t("common.disabled")})`;
      }
      return `${forge.name} (${this.$t("discover.not_configured")})`;
    },
    onPrimaryAction() {
      if (!this.currentVariant) {
        return;
      }
      if (this.activeConfiguredForge) {
        this.$emit("install-variant", {
          app: this.app,
          variant: this.currentVariant,
          repoName: this.activeConfiguredForge.local_name,
        });
      } else if (this.disabledConfiguredForge) {
        this.$emit("enable-forge-and-install", {
          app: this.app,
          variant: this.currentVariant,
          forge: this.disabledConfiguredForge,
        });
      } else if (this.primaryUnconfiguredForge) {
        this.$emit("add-forge-and-install", {
          app: this.app,
          variant: this.currentVariant,
          forge: this.primaryUnconfiguredForge,
        });
      }
    },
  },
};
</script>

<style scoped lang="scss">
@import "../styles/carbon-utils";

.br-checks-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(12rem, 1fr));
  gap: $spacing-03;
}

.br-check-item {
  display: flex;
  align-items: center;
  gap: $spacing-02;
  font-size: 0.8125rem;
}

.br-check-pass {
  fill: $support-02;
  flex-shrink: 0;
}

.br-check-fail {
  fill: $support-01;
  flex-shrink: 0;
}

.br-screenshots {
  display: flex;
  flex-wrap: wrap;
  gap: $spacing-03;
}

.br-shot-link {
  display: block;
  width: 11rem;
  height: 7rem;
  border: 1px solid $ui-03;
  overflow: hidden;
  background-color: $ui-02;

  img {
    width: 100%;
    height: 100%;
    object-fit: cover;
  }
}
</style>
