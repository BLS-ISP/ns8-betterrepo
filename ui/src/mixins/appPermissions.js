/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

export default {
  methods: {
    resolveAppPermissions(rootfull, authzEntries) {
      const permissions = [];

      if (rootfull) {
        permissions.push({
          raw: "org.nethserver.rootfull",
          description: this.$t("permissions.rootfull"),
          target: this.$t("permissions.targets.node"),
          elevated: true,
        });
      }

      const entries = Array.isArray(authzEntries)
        ? authzEntries
        : String(authzEntries || "")
            .trim()
            .split(/\s+/);

      const rolesBySelector = new Map();
      for (const entry of entries) {
        if (typeof entry !== "string" || !entry.trim()) {
          continue;
        }
        const trimmed = entry.trim();
        const sep = trimmed.indexOf(":");
        if (sep < 1) {
          continue;
        }
        const selector = trimmed.slice(0, sep);
        const roles = trimmed
          .slice(sep + 1)
          .split(",")
          .map((r) => r.trim())
          .filter(Boolean);
        rolesBySelector.delete(selector);
        rolesBySelector.set(selector, roles);
      }

      for (const [selector, roles] of rolesBySelector) {
        const at = selector.indexOf("@");
        const module = at < 0 ? selector : selector.slice(0, at);
        const scope = at < 0 ? "" : selector.slice(at + 1);

        for (const role of new Set(roles)) {
          if (!role || (module === "self" && role === "selfadm")) {
            continue;
          }
          permissions.push(
            this.describePermission(module, scope, role, `${selector}:${role}`)
          );
        }
      }
      return permissions;
    },
    describePermission(module, scope, role, raw) {
      const nodeId = !scope && /^\d+$/.test(module) ? module : "";
      const agentType = nodeId ? "node" : module;
      const resolved = scope || agentType === "node" || agentType === "cluster";
      const moduleName = module.charAt(0).toUpperCase() + module.slice(1);
      const pairKey = `permissions.roles.${agentType}_${role}`;
      const coreRoleKey = `permissions.core_roles.${role}`;
      let description;

      if (resolved && this.$te(pairKey)) {
        description = this.$t(pairKey);
      } else if (resolved && this.$te(coreRoleKey)) {
        description = this.$t(coreRoleKey, { module: moduleName });
      } else {
        description = this.$t("permissions.generic", {
          role,
          module: moduleName,
        });
      }

      let target = moduleName;
      if (nodeId) {
        target = this.$t("permissions.targets.node_id", { id: nodeId });
      } else {
        const targetKey = scope
          ? `permissions.scopes.${scope}`
          : `permissions.targets.${module}`;
        if (this.$te(targetKey)) {
          target = this.$t(targetKey, { module: moduleName });
        }
      }
      return { raw, description, target, elevated: false };
    },
  },
};
