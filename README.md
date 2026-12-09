# BetterRepo

BetterRepo brings community application discovery, numeric repository priorities, lossless multi-repository subversion selection, and per-instance version tracking to NethServer 8 as a standalone, zero-container Cluster Admin module.

## Why BetterRepo?

- **Community App Discovery (`ns8-apps` + custom catalogs):** Browse 240+ apps across 15+ community forges with category/forge/tier filters, multi-variant comparison, 9-check quality gate meter, screenshots, permission breakdown, and one-click repository consent + installation.
- **Integrated CVE Security Scanning (`BLS-ISP/ns8-cveScan`):** Automatically enriches every catalog variant, configured repository, community forge, and installed cluster instance with Trivy SBOM & CISA KEV vulnerability summaries, severity filters, lowest-risk sorting, per-image breakdowns, prioritized CVE lists, and direct links to per-app and per-repository reports on `ns8-cveScan` (configurable HTTPS endpoint; zero outbound requests when disabled).
- **No More `Z → A` Repository Shadowing:** Assign explicit numeric priorities (`0–1000`, defaults: Official `100`, NethForge `80`, Community `50`) and inspect **every** repository's versions without lower-priority offers being silently dropped.
- **Full Subversion Selection (Install & Update):** Install any compatible version or subversion from any configured repository, and update installed instances to any server-validated (`min-from` & worker-node `min-core`) target tag.
- **Per-Instance Repository Pinning & Version Tracks:** Pin any instance to a specific repository and/or follow `Latest`, `<major>.x`, `<major>.<minor>.x`, or `=<semver>` tracks.
- **Admin Freedom for `rootfull` Modules:** Clearly flags `rootfull` and uncertified applications with transparent warnings (including on subscribed clusters) without hard-blocking installation — cluster administrators decide for themselves.
- **Zero-Footprint Architecture:** No running daemon containers, no open TCP/UDP ports, zero idle RAM usage, 100% rootless (`org.nethserver.rootfull=0`), and survives all official `ns8-core` updates.

## Installation

### Option 1: Via BLS-ISP NethForge Repository (Recommended)

Add the BLS-ISP NethForge repository in NethServer 8 Cluster Admin (**Settings → Software repositories → Add repository**):

- **Name:** `bls-isp`
- **URL:** `https://raw.githubusercontent.com/BLS-ISP/ns8-nethforge/repomd/ns8/updates/`

Then install **BetterRepo** directly from the catalog.

### Option 2: Direct CLI Installation

```bash
add-module ghcr.io/bls-isp/betterrepo:latest 1
```

Once installed, open **Cluster Admin → Applications → BetterRepo**.

## Update

```bash
api-cli run update-module --data '{"module_url":"ghcr.io/bls-isp/betterrepo:latest","instances":["betterrepo1"],"force":true}'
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

# Configure catalog and CVE scanner settings
api-cli run module/betterrepo1/configure-module --data '{"catalog_enabled":true,"catalog_url":"https://nethserver.github.io/ns8-apps/catalog.json","cve_enabled":true,"cve_url":"https://bls-isp.github.io/ns8-cveScan/cve-report.json","show_testing_by_default":false,"auto_pin_on_install":true}'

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

# JS unit tests
node --test tests/unit/*.test.mjs

# UI lint & build
cd ui
NODE_OPTIONS=--openssl-legacy-provider yarn install --immutable
NODE_OPTIONS=--openssl-legacy-provider yarn lint --no-fix --max-warnings=0
NODE_OPTIONS=--openssl-legacy-provider yarn build
```

## Uninstall

```bash
remove-module --no-preserve betterrepo1
```

## Credits

Community catalog powered by [NethServer/ns8-apps](https://github.com/NethServer/ns8-apps) (created by `@stephdl` and the NethServer community).
Automated container CVE vulnerability feed powered by [BLS-ISP/ns8-cveScan](https://github.com/BLS-ISP/ns8-cveScan) ([live dashboard](https://bls-isp.github.io/ns8-cveScan/)).

## License

GPL-3.0-or-later — see [LICENSE](LICENSE).
