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
      <div v-if="app && currentVariant" class="br-inspector-body">
        <!-- Header with logo and status tags -->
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
                v-if="currentQuality.total > 0"
                :kind="gradeTagKind(currentQuality.grade)"
                size="sm"
                :label="
                  $t('quality.grade_badge', {
                    passed: currentQuality.passed,
                    total: currentQuality.total,
                    grade: gradeLabel(currentQuality.grade),
                  })
                "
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
                v-else
                kind="teal"
                size="sm"
                :label="$t('quality.rootless')"
              />
              <NsTag
                :kind="activityBadgeKind(currentQuality.activity_status)"
                size="sm"
                :label="activityLabel(currentQuality.activity_status)"
              />
              <NsTag
                v-if="currentCve"
                :kind="variantCveTagKind(currentCve)"
                size="sm"
                :label="variantCveLabel(currentCve)"
              />
            </div>
          </div>
        </div>

        <!-- Side-by-side Variant Comparison Table when multiple maintainers offer this app -->
        <div v-if="app.variants && app.variants.length > 1" class="br-mb-05">
          <h6 class="br-mb-03">
            {{
              $t("quality.compare_variants_title", {
                count: app.variants.length,
              })
            }}
          </h6>
          <cv-structured-list condensed>
            <template slot="headings">
              <cv-structured-list-heading>{{
                $t("quality.col_maintainer")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_quality")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_cve")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_version")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_runtime")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_activity")
              }}</cv-structured-list-heading>
              <cv-structured-list-heading>{{
                $t("quality.col_stars")
              }}</cv-structured-list-heading>
            </template>
            <template slot="items">
              <cv-structured-list-item
                v-for="(v, idx) in app.variants"
                :key="v.source + '-' + idx"
                class="br-variant-row"
                :class="{ 'is-selected': Number(selectedVariantIndex) === idx }"
                @click.native="selectedVariantIndex = String(idx)"
              >
                <cv-structured-list-data>
                  <div>
                    <strong>{{ v.developer }}</strong>
                    <NsTag
                      v-if="idx === bestVariantIdx"
                      kind="green"
                      size="sm"
                      :label="$t('quality.recommended')"
                    />
                  </div>
                  <div class="br-app-source">{{ v.source }}</div>
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <NsTag
                    :kind="gradeTagKind(variantQuality(v).grade)"
                    size="sm"
                    :label="
                      variantQuality(v).passed + '/' + variantQuality(v).total
                    "
                  />
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <NsTag
                    v-if="v.cve"
                    :kind="variantCveTagKind(v.cve)"
                    size="sm"
                    :label="variantCveLabel(v.cve)"
                  />
                  <span v-else class="br-muted">-</span>
                </cv-structured-list-data>
                <cv-structured-list-data class="br-mono">
                  {{ v.stable || v.testing || "-" }}
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <NsTag
                    :kind="v.rootfull ? 'red' : 'teal'"
                    size="sm"
                    :label="
                      v.rootfull
                        ? $t('common.rootfull')
                        : $t('quality.rootless')
                    "
                  />
                </cv-structured-list-data>
                <cv-structured-list-data>
                  <NsTag
                    :kind="activityBadgeKind(variantQuality(v).activity_status)"
                    size="sm"
                    :label="activityLabel(variantQuality(v).activity_status)"
                  />
                </cv-structured-list-data>
                <cv-structured-list-data>
                  {{ typeof v.stars === "number" ? "★ " + v.stars : "-" }}
                </cv-structured-list-data>
              </cv-structured-list-item>
            </template>
          </cv-structured-list>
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
          v-if="currentVariant.archived"
          kind="warning"
          :title="$t('quality.archived_warning_title')"
          :description="$t('quality.archived_warning_desc')"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-else-if="currentQuality.is_stale"
          kind="warning"
          :title="$t('quality.stale_warning_title')"
          :description="$t('quality.stale_warning_desc')"
          :showCloseButton="false"
          class="br-mb-05"
        />

        <NsInlineNotification
          v-if="currentCveCounts.kev > 0"
          kind="warning"
          :title="
            $t('cve.kev_warning_title', {
              count: currentCveCounts.kev,
            })
          "
          :description="$t('cve.kev_warning_desc')"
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

        <!-- Forges & installed instances (directly linked with ns8-cveScan repo reports) -->
        <div class="br-mb-05">
          <h6 class="br-mb-03">{{ $t("discover.available_in_forges") }}</h6>
          <div class="br-cve-repo-chips">
            <div
              v-for="forge in variantForges"
              :key="forge.id"
              class="br-cve-repo-chip"
            >
              <NsTag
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
              <a
                v-if="forge.cve && isSafeUrl(forge.cve.report_url)"
                :href="forge.cve.report_url"
                target="_blank"
                rel="noopener noreferrer"
                class="br-cve-link"
              >
                {{ $t("cve.repo_scan_link") }} ↗
              </a>
            </div>
          </div>
        </div>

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

        <!-- PILLAR 1: Packaging & Metadata Quality Gates -->
        <div v-if="checkEntries.length > 0" class="br-pillar">
          <div class="br-pillar-header">
            <h6>
              {{ $t("quality.pillar_packaging") }} ·
              {{ currentQuality.passed }}/{{ currentQuality.total }} ({{
                currentQuality.percent
              }}%)
            </h6>
            <cv-link
              :href="qualityGuideUrl"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ $t("quality.how_to_improve") }}
            </cv-link>
          </div>
          <div class="br-qg-meter br-mb-05" aria-hidden="true">
            <span
              v-for="chk in checkEntries"
              :key="'bar-' + chk.key"
              class="br-qg-seg"
              :class="[
                chk.ok ? 'is-pass' : 'is-fail',
                'grade-' + currentQuality.grade,
              ]"
            />
          </div>
          <div class="br-checks-grid">
            <div
              v-for="chk in checkEntries"
              :key="chk.key"
              class="br-check-card"
              :class="{ 'is-failed': !chk.ok }"
            >
              <div class="br-check-item">
                <CheckmarkFilled16 v-if="chk.ok" class="br-check-pass" />
                <CloseFilled16 v-else class="br-check-fail" />
                <strong>{{ chk.label }}</strong>
              </div>
              <div v-if="chk.hint" class="br-check-hint">{{ chk.hint }}</div>
            </div>
          </div>
        </div>

        <!-- PILLAR 1B: CVE Vulnerability Scan (ns8-cveScan) -->
        <div v-if="currentCve" class="br-pillar">
          <div class="br-pillar-header">
            <div class="br-gap-03">
              <h6>{{ $t("cve.pillar_title") }}</h6>
              <NsTag
                :kind="variantCveTagKind(currentCve)"
                size="sm"
                :label="variantCveLabel(currentCve)"
              />
              <NsTag
                v-if="currentCve.status === 'partial'"
                kind="warm-gray"
                size="sm"
                :label="
                  $t('cve.partial_badge', {
                    scanned: currentCve.images_scanned,
                    total: currentCve.images_total,
                  })
                "
              />
            </div>
            <cv-link
              v-if="isSafeUrl(currentCve.report_url)"
              :href="currentCve.report_url"
              target="_blank"
              rel="noopener noreferrer"
            >
              {{ $t("cve.open_full_report") }} ↗
            </cv-link>
          </div>

          <div class="br-meta-strip br-mb-03">
            <span v-if="currentCve.scanned_version">
              {{
                $t("cve.scanned_version", {
                  version: currentCve.scanned_version,
                })
              }}
            </span>
            <span
              v-if="
                currentCve.max_cvss !== null &&
                currentCve.max_cvss !== undefined
              "
            >
              {{ $t("cve.max_cvss", { score: currentCve.max_cvss }) }}
            </span>
            <span v-if="cveScanTimestamp">
              {{
                $t("cve.last_scan", { date: formatShortDate(cveScanTimestamp) })
              }}
            </span>
            <span v-if="currentCveCounts.unique_cves > 0">
              {{
                $t("cve.unique_cves_count", {
                  count: currentCveCounts.unique_cves,
                })
              }}
            </span>
          </div>

          <div class="br-cve-sev-grid">
            <div class="br-cve-sev-box is-kev">
              <div class="br-metric-label">{{ $t("cve.sev_kev") }}</div>
              <div class="br-metric-val">{{ currentCveCounts.kev }}</div>
            </div>
            <div class="br-cve-sev-box is-crit">
              <div class="br-metric-label">{{ $t("cve.sev_critical") }}</div>
              <div class="br-metric-val">{{ currentCveCounts.CRITICAL }}</div>
            </div>
            <div class="br-cve-sev-box is-high">
              <div class="br-metric-label">{{ $t("cve.sev_high") }}</div>
              <div class="br-metric-val">{{ currentCveCounts.HIGH }}</div>
            </div>
            <div class="br-cve-sev-box is-med">
              <div class="br-metric-label">{{ $t("cve.sev_med_low") }}</div>
              <div class="br-metric-val">
                {{ currentCveCounts.MEDIUM + currentCveCounts.LOW }}
              </div>
            </div>
            <div class="br-cve-sev-box is-fix">
              <div class="br-metric-label">{{ $t("cve.sev_fixable") }}</div>
              <div class="br-metric-val">{{ currentCveCounts.fixable }}</div>
            </div>
          </div>

          <!-- Per-image scan breakdown -->
          <div
            v-if="currentCve.images && currentCve.images.length > 0"
            class="br-mb-03"
          >
            <div class="br-metric-label br-mb-03">
              {{ $t("cve.scanned_images_title") }}
            </div>
            <cv-structured-list condensed>
              <template slot="headings">
                <cv-structured-list-heading>{{
                  $t("cve.col_image")
                }}</cv-structured-list-heading>
                <cv-structured-list-heading>{{
                  $t("cve.col_os")
                }}</cv-structured-list-heading>
                <cv-structured-list-heading>{{
                  $t("cve.col_findings")
                }}</cv-structured-list-heading>
              </template>
              <template slot="items">
                <cv-structured-list-item
                  v-for="img in currentCve.images"
                  :key="img.ref"
                >
                  <cv-structured-list-data class="br-mono br-break-word">
                    <a
                      v-if="isSafeUrl(img.report_url)"
                      :href="img.report_url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="br-cve-link"
                    >
                      {{ img.ref }} ↗
                    </a>
                    <span v-else>{{ img.ref }}</span>
                  </cv-structured-list-data>
                  <cv-structured-list-data>
                    {{ img.os || "-" }}
                  </cv-structured-list-data>
                  <cv-structured-list-data>
                    <NsTag
                      :kind="variantCveTagKind(img)"
                      size="sm"
                      :label="variantCveLabel(img)"
                    />
                  </cv-structured-list-data>
                </cv-structured-list-item>
              </template>
            </cv-structured-list>
          </div>

          <!-- Top prioritized CVEs -->
          <div
            v-if="currentCve.top_cves && currentCve.top_cves.length > 0"
            class="br-mt-04"
          >
            <div class="br-metric-label br-mb-03">
              {{
                $t("cve.top_cves_title", {
                  shown: currentCve.top_cves.length,
                  total:
                    currentCveCounts.unique_cves || currentCve.top_cves.length,
                })
              }}
            </div>
            <cv-structured-list condensed>
              <template slot="headings">
                <cv-structured-list-heading>{{
                  $t("cve.col_cve_id")
                }}</cv-structured-list-heading>
                <cv-structured-list-heading>{{
                  $t("cve.col_severity")
                }}</cv-structured-list-heading>
                <cv-structured-list-heading>{{
                  $t("cve.col_cvss")
                }}</cv-structured-list-heading>
                <cv-structured-list-heading>{{
                  $t("cve.col_title")
                }}</cv-structured-list-heading>
              </template>
              <template slot="items">
                <cv-structured-list-item
                  v-for="item in currentCve.top_cves"
                  :key="item.id"
                >
                  <cv-structured-list-data class="br-mono">
                    <a
                      v-if="isSafeUrl(item.primary_url || item.report_url)"
                      :href="item.primary_url || item.report_url"
                      target="_blank"
                      rel="noopener noreferrer"
                      class="br-cve-link"
                    >
                      {{ item.id }} ↗
                    </a>
                    <span v-else>{{ item.id }}</span>
                  </cv-structured-list-data>
                  <cv-structured-list-data>
                    <div class="br-gap-03">
                      <NsTag
                        :kind="severityTagKind(item.severity)"
                        size="sm"
                        :label="item.severity"
                      />
                      <NsTag
                        v-if="item.kev"
                        kind="red"
                        size="sm"
                        :label="$t('cve.kev_tag')"
                      />
                    </div>
                  </cv-structured-list-data>
                  <cv-structured-list-data class="br-mono">
                    {{
                      item.cvss_score !== null && item.cvss_score !== undefined
                        ? item.cvss_score.toFixed(1)
                        : "-"
                    }}
                  </cv-structured-list-data>
                  <cv-structured-list-data class="br-cve-title-cell">
                    {{ item.title || "-" }}
                  </cv-structured-list-data>
                </cv-structured-list-item>
              </template>
            </cv-structured-list>
          </div>
          <p v-else-if="currentCve.status === 'pending'" class="br-muted">
            {{ $t("cve.pending_explanation") }}
          </p>
          <p v-else-if="currentCve.status === 'no_images'" class="br-muted">
            {{ $t("cve.no_images_explanation") }}
          </p>
        </div>

        <!-- PILLAR 2: Security & Runtime Footprint -->
        <div class="br-pillar">
          <div class="br-pillar-header">
            <h6>{{ $t("quality.pillar_runtime") }}</h6>
          </div>
          <div class="br-metric-grid">
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_runtime") }}
              </div>
              <div class="br-metric-val">
                {{
                  currentVariant.rootfull
                    ? $t("common.rootfull")
                    : $t("quality.rootless")
                }}
              </div>
            </div>
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_min_core") }}
              </div>
              <div class="br-metric-val br-mono">
                {{ currentVariant.min_core || $t("quality.not_declared") }}
              </div>
            </div>
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_ports") }}
              </div>
              <div class="br-metric-val">
                {{
                  $t("quality.ports_summary", {
                    tcp: currentQuality.tcp_ports,
                    udp: currentQuality.udp_ports,
                  })
                }}
              </div>
            </div>
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_footprint") }}
              </div>
              <div class="br-metric-val">
                {{
                  $t("quality.footprint_summary", {
                    images: currentQuality.images_count,
                    volumes: currentQuality.volumes_count,
                  })
                }}
              </div>
            </div>
          </div>

          <div v-if="techImages.length > 0" class="br-mb-03">
            <div class="br-metric-label br-mb-03">
              {{ $t("quality.container_images") }}
            </div>
            <div class="br-gap-03">
              <NsTag
                v-for="img in techImages"
                :key="img"
                kind="gray"
                size="sm"
                :label="img"
              />
            </div>
          </div>

          <div class="br-mt-04">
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
        </div>

        <!-- PILLAR 3: Maintenance & Community Health -->
        <div class="br-pillar">
          <div class="br-pillar-header">
            <h6>{{ $t("quality.pillar_maintenance") }}</h6>
            <NsTag
              :kind="activityBadgeKind(currentQuality.activity_status)"
              size="sm"
              :label="activityLabel(currentQuality.activity_status)"
            />
          </div>
          <div class="br-metric-grid">
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_last_release") }}
              </div>
              <div class="br-metric-val">
                {{ formatShortDate(currentVariant.released_at) }}
              </div>
            </div>
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_last_push") }}
              </div>
              <div class="br-metric-val">
                {{ formatShortDate(currentVariant.pushed_at) }}
              </div>
            </div>
            <div class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_stars") }}
              </div>
              <div class="br-metric-val">
                {{
                  typeof currentVariant.stars === "number"
                    ? "★ " + currentVariant.stars
                    : "-"
                }}
              </div>
            </div>
            <div v-if="leaderCoreVersion" class="br-metric-box">
              <div class="br-metric-label">
                {{ $t("quality.metric_cluster_core") }}
              </div>
              <div class="br-metric-val br-mono">
                {{ leaderCoreVersion }}
              </div>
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
              <img
                :src="shot"
                :alt="`${displayAppName} screenshot ${sIdx + 1}`"
              />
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
import {
  QUALITY_GUIDE_URL,
  activityTagKind,
  getOrderedCheckKeys,
  getVariantQuality,
  qualityGradeTagKind,
  recommendedVariantIndex,
} from "@/utils/qualityGates";
import {
  cveCounts,
  cveSeverityTagKind,
  cveTagKind,
  formatCveShortLabel,
} from "@/utils/cveStatus";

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
    leaderCoreVersion: {
      type: String,
      default: "",
    },
    cveMeta: {
      type: Object,
      default: null,
    },
  },
  data() {
    return {
      selectedVariantIndex: "0",
      logoFallback: false,
      qualityGuideUrl: QUALITY_GUIDE_URL,
    };
  },
  computed: {
    bestVariantIdx() {
      return recommendedVariantIndex((this.app && this.app.variants) || []);
    },
    currentVariant() {
      if (!this.app || !Array.isArray(this.app.variants)) {
        return null;
      }
      const idx = parseInt(this.selectedVariantIndex, 10) || 0;
      return this.app.variants[idx] || this.app.variants[0] || null;
    },
    currentQuality() {
      return getVariantQuality(this.currentVariant);
    },
    currentCve() {
      return (this.currentVariant && this.currentVariant.cve) || null;
    },
    currentCveCounts() {
      return cveCounts(this.currentCve);
    },
    cveScanTimestamp() {
      return (
        (this.currentCve && this.currentCve.scanned_at) ||
        (this.cveMeta && this.cveMeta.generated_at) ||
        ""
      );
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
    techImages() {
      const tech = (this.currentVariant && this.currentVariant.tech) || {};
      return Array.isArray(tech.images) ? tech.images : [];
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
      return getOrderedCheckKeys(checks).map((key) => {
        const ok = Boolean(checks[key]);
        const hintKey = `quality.check_hints.${key}`;
        return {
          key,
          ok,
          label: this.$te(`discover.checks.${key}`)
            ? this.$t(`discover.checks.${key}`)
            : key.replace(/_/g, " "),
          hint: !ok && this.$te(hintKey) ? this.$t(hintKey) : "",
        };
      });
    },
    safeScreenshots() {
      const shots =
        (this.currentVariant && this.currentVariant.screenshots) || [];
      return shots.filter((s) => isSafeHttpUrl(s));
    },
    safeLinks() {
      const docs = (this.currentVariant && this.currentVariant.docs) || {};
      const codeUrl =
        (this.currentVariant && this.currentVariant.code_url) || docs.code_url;
      const out = [];
      if (isSafeHttpUrl(docs.documentation_url)) {
        out.push({
          label: this.$t("discover.documentation"),
          url: docs.documentation_url,
        });
      }
      if (isSafeHttpUrl(codeUrl)) {
        out.push({
          label: this.$t("discover.source_code"),
          url: codeUrl,
        });
      }
      if (isSafeHttpUrl(docs.bug_url)) {
        out.push({
          label: this.$t("discover.bug_tracker"),
          url: docs.bug_url,
        });
      }
      if (isSafeHttpUrl(docs.relnotes_url)) {
        out.push({
          label: this.$t("quality.release_notes"),
          url: docs.relnotes_url,
        });
      }
      if (this.currentCve && isSafeHttpUrl(this.currentCve.report_url)) {
        out.push({
          label: this.$t("cve.open_full_report"),
          url: this.currentCve.report_url,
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
      this.selectedVariantIndex = String(this.bestVariantIdx);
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
    variantQuality(v) {
      return getVariantQuality(v);
    },
    isSafeUrl(url) {
      return isSafeHttpUrl(url);
    },
    variantCveTagKind(cve) {
      return cveTagKind(cve);
    },
    variantCveLabel(cve) {
      return formatCveShortLabel(cve, (k, p) => this.$t(k, p));
    },
    severityTagKind(sev) {
      return cveSeverityTagKind(sev);
    },
    gradeTagKind(grade) {
      return qualityGradeTagKind(grade);
    },
    gradeLabel(grade) {
      const key = `quality.grades.${grade}`;
      return this.$te(key) ? this.$t(key) : grade;
    },
    activityBadgeKind(status) {
      return activityTagKind(status);
    },
    activityLabel(status) {
      const key = `quality.activity.${status}`;
      return this.$te(key) ? this.$t(key) : status;
    },
    formatShortDate(iso) {
      if (!iso) {
        return "-";
      }
      const d = new Date(iso);
      if (Number.isNaN(d.getTime())) {
        return "-";
      }
      return d.toISOString().slice(0, 10);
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
  grid-template-columns: repeat(auto-fill, minmax(13.5rem, 1fr));
  gap: $spacing-03;
}

.br-check-card {
  background-color: $ui-01;
  border: 1px solid $ui-03;
  padding: $spacing-03;

  &.is-failed {
    border-left: 3px solid $support-01;
  }
}

.br-check-item {
  display: flex;
  align-items: center;
  gap: $spacing-02;
  font-size: 0.8125rem;
}

.br-check-hint {
  font-size: 0.75rem;
  color: $text-02;
  margin-top: $spacing-02;
  line-height: 1.35;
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
