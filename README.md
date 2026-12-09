# ns8-betterrepo

**BetterRepo** is a standalone, rootless, zero-container NethServer 8 module that adds a full-featured **Community App Store, Multi-Repository Priority Resolver, Subversion Installer/Updater, and Per-Instance Version Track Manager** directly inside the NS8 Cluster Admin UI — with **zero modifications to `ns8-core`**.

## Why BetterRepo?

- **Community App Discovery (`ns8-apps` + custom catalogs):** Browse 240+ apps across 15+ community forges with category/forge/tier filters, multi-variant comparison, 9-check quality score, screenshots, permission breakdown, and one-click repository consent + installation.
- **No More `Z → A` Repository Shadowing:** Assign explicit numeric priorities (`0–1000`, defaults: Official `100`, NethForge `80`, Community `50`) and inspect **every** repository's versions without lower-priority offers being silently dropped.
- **Full Subversion Selection (Install & Update):** Install any compatible version or subversion from any configured repository, and update installed instances to any server-validated (`min-from` & worker-node `min-core`) target tag.
- **Per-Instance Repository Pinning & Version Tracks:** Pin any instance to a specific repository and/or follow `Latest`, `<major>.x`, `<major>.<minor>.x`, or `=<semver>` tracks.
- **Admin Freedom for `rootfull` Modules:** Clearly flags `rootfull` and uncertified applications with transparent warnings (including on subscribed clusters) without hard-blocking installation — cluster administrators decide for themselves.
- **Zero-Footprint Architecture:** No running daemon containers, no open TCP/UDP ports, zero idle RAM usage, 100% rootless (`org.nethserver.rootfull=0`), and survives all official `ns8-core` updates.

## Installation

Install directly from GitHub Container Registry on any NethServer 8 cluster:

```bash
add-module ghcr.io/generablack/betterrepo:latest 1
```

Once installed, open **Cluster Admin → Applications → BetterRepo**.

## Update

```bash
api-cli run update-module --data '{"module_url":"ghcr.io/generablack/betterrepo:latest","instances":["betterrepo1"],"force":true}'
```

## Backup, Restore & Clone

All BetterRepo settings, numeric repository priorities, per-instance repository pins, and version tracks are automatically persisted to `state/betterrepo-state.json` and included in standard NS8 Restic backups (`etc/state-include.conf`), module restores, and module clones.

## Architecture

- **Read cluster state:** Uses the built-in NS8 module Redis read-only ACL (`%R~cluster/*`, `%R~node/*`, `%R~module/*`) and fetches enabled repositories' `repodata.json` concurrently with per-module Redis caching (`module/<id>/*`).
- **Write BetterRepo state:** Stores configuration, repo priorities, instance policies, and caches strictly inside its own `module/<id>/*` Redis namespace plus `state/betterrepo-state.json`.
- **Cluster operations:** Runs `add-module`, `update-module`, `add-repository`, `alter-repository`, `remove-repository`, `clean-repositories-cache`, and `list-mountpoints` via `@nethserver/ns8-ui-lib` using the signed-in Cluster Admin's own session token — requiring **zero** elevated module authorizations.

## CLI Actions

```bash
# Read BetterRepo configuration
api-cli run module/betterrepo1/get-configuration

# Configure catalog settings
api-cli run module/betterrepo1/configure-module --data '{"catalog_enabled":true,"catalog_url":"https://nethserver.github.io/ns8-apps/catalog.json","show_testing_by_default":false,"auto_pin_on_install":true}'

# Fetch unified cluster overview (repositories, installed apps, available apps, optional catalog)
api-cli run module/betterrepo1/get-overview --data '{"include_catalog":true,"force_refresh":false}'

# Set numeric priority (0-1000) for a repository
api-cli run module/betterrepo1/set-repo-priority --data '{"name":"mrmarkuz","priority":75}'

# Pin an instance to a repository and/or version track
api-cli run module/betterrepo1/set-instance-policy --data '{"instance":"glpi1","repository":"geniusdynamics","version_track":"1.2.x"}'

# Clear BetterRepo caches
api-cli run module/betterrepo1/refresh-cache
```

## Testing

```bash
# Python unit & schema tests
pytest tests/unit -v

# UI lint & build
cd ui
NODE_OPTIONS=--openssl-legacy-provider yarn install
NODE_OPTIONS=--openssl-legacy-provider yarn lint --no-fix --max-warnings=0
NODE_OPTIONS=--openssl-legacy-provider yarn build
```

## Uninstall

```bash
remove-module --no-preserve betterrepo1
```

## Credits

Community catalog powered by [NethServer/ns8-apps](https://github.com/NethServer/ns8-apps) (created by `@stephdl` and the NethServer community).

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
