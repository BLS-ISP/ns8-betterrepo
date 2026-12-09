<!--
  Copyright (C) 2026 GeneraBlack
  SPDX-License-Identifier: GPL-3.0-or-later
-->
<template>
  <div class="app-side-menu-content">
    <div class="instance-name">
      <div v-if="instanceLabel">{{ instanceLabel }}</div>
      <div v-else-if="instanceName">{{ instanceName }}</div>
      <cv-skeleton-text
        v-else
        :width="instanceNameSkeletonWidth"
      ></cv-skeleton-text>
    </div>

    <cv-side-nav-items>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'discover')"
        :class="{ 'current-page': isLinkActive('discover') }"
      >
        <template v-slot:nav-icon><Compass20 /></template>
        <span>{{ $t("nav.discover") }}</span>
      </cv-side-nav-link>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'installed')"
        :class="{ 'current-page': isLinkActive('installed') }"
      >
        <template v-slot:nav-icon><Application20 /></template>
        <span class="nav-label-row">
          <span>{{ $t("nav.installed") }}</span>
          <NsTag
            v-if="updatesAvailableCount > 0"
            kind="blue"
            size="sm"
            :label="String(updatesAvailableCount)"
            class="nav-badge"
          />
        </span>
      </cv-side-nav-link>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'repositories')"
        :class="{ 'current-page': isLinkActive('repositories') }"
      >
        <template v-slot:nav-icon><Catalog20 /></template>
        <span>{{ $t("nav.repositories") }}</span>
      </cv-side-nav-link>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'settings')"
        :class="{ 'current-page': isLinkActive('settings') }"
      >
        <template v-slot:nav-icon><Settings20 /></template>
        <span>{{ $t("settings.title") }}</span>
      </cv-side-nav-link>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'status')"
        :class="{ 'current-page': isLinkActive('status') }"
      >
        <template v-slot:nav-icon><Activity20 /></template>
        <span>{{ $t("status.title") }}</span>
      </cv-side-nav-link>
      <cv-side-nav-link
        @click="goToAppPage(instanceName, 'about')"
        :class="{ 'current-page': isLinkActive('about') }"
      >
        <template v-slot:nav-icon><Information20 /></template>
        <span>{{ $t("about.title") }}</span>
      </cv-side-nav-link>
    </cv-side-nav-items>
  </div>
</template>

<script>
import Compass20 from "@carbon/icons-vue/es/compass/20";
import Application20 from "@carbon/icons-vue/es/application/20";
import Catalog20 from "@carbon/icons-vue/es/catalog/20";
import Settings20 from "@carbon/icons-vue/es/settings/20";
import Activity20 from "@carbon/icons-vue/es/activity/20";
import Information20 from "@carbon/icons-vue/es/information/20";
import { mapGetters, mapState } from "vuex";
import { UtilService } from "@nethserver/ns8-ui-lib";
import AppRoutingMixin from "@/mixins/appRouting";

export default {
  name: "AppSideMenuContent",
  components: {
    Compass20,
    Application20,
    Catalog20,
    Settings20,
    Activity20,
    Information20,
  },
  mixins: [AppRoutingMixin, UtilService],
  data() {
    return {
      instanceNameSkeletonWidth: "70%",
    };
  },
  computed: {
    ...mapState(["instanceName", "instanceLabel", "core"]),
    ...mapGetters(["updatesAvailableCount"]),
  },
  created() {
    this.$root.$on("appNavigation", this.onAppNavigation);
  },
  beforeDestroy() {
    this.$root.$off("appNavigation", this.onAppNavigation);
  },
  methods: {
    isLinkActive(page) {
      return this.getPage() === page;
    },
    onAppNavigation() {
      this.$forceUpdate();
    },
  },
};
</script>

<style scoped lang="scss">
.instance-name span {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.nav-label-row {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.nav-badge {
  margin: 0;
}
</style>
