/*
 * Copyright (C) 2026 GeneraBlack
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

/**
 * Manages UUID-scoped task event listeners on core.$root for NS8 external module UIs.
 * Automatically detaches all unfired sibling events (completed / aborted /
 * validation-failed / validation-ok) on any terminal outcome, submission failure,
 * and component beforeDestroy().
 */
export default {
  created() {
    this._activeTaskCleanups = new Set();
  },
  beforeDestroy() {
    if (!this._activeTaskCleanups) {
      return;
    }
    for (const cleanup of Array.from(this._activeTaskCleanups)) {
      cleanup();
    }
    this._activeTaskCleanups.clear();
  },
  methods: {
    getTaskBus() {
      if (this.core && this.core.$root) {
        return this.core.$root;
      }
      if (window.parent && window.parent.core && window.parent.core.$root) {
        return window.parent.core.$root;
      }
      return this.$root;
    },
    registerCoreTaskListeners(taskAction, eventId, handlers = {}) {
      if (!this._activeTaskCleanups) {
        this._activeTaskCleanups = new Set();
      }
      const bus = this.getTaskBus();
      const pairs = [];
      let cleaned = false;

      const cleanup = () => {
        if (cleaned) {
          return;
        }
        cleaned = true;
        for (const [eventName, fn] of pairs) {
          bus.$off(eventName, fn);
        }
        this._activeTaskCleanups.delete(cleanup);
      };

      const bindTerminal = (suffix, cb) => {
        if (!cb) {
          return;
        }
        const eventName = `${taskAction}-${suffix}-${eventId}`;
        const wrapped = (...args) => {
          cleanup();
          cb(...args);
        };
        pairs.push([eventName, wrapped]);
        bus.$once(eventName, wrapped);
      };

      if (handlers.validationOk) {
        const eventName = `${taskAction}-validation-ok-${eventId}`;
        const wrapped = (...args) => {
          handlers.validationOk(...args);
        };
        pairs.push([eventName, wrapped]);
        bus.$once(eventName, wrapped);
      }

      bindTerminal("completed", handlers.completed);
      bindTerminal("aborted", handlers.aborted);
      bindTerminal("validation-failed", handlers.validationFailed);

      this._activeTaskCleanups.add(cleanup);
      return cleanup;
    },
  },
};
