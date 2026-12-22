# nuviotv-patches

Personal patch series + release pipeline for
[NuvioTV](https://github.com/NuvioMedia/NuvioTV),
[NuvioMobile](https://github.com/NuvioMedia/NuvioMobile) and
[NuvioDesktop](https://github.com/NuvioMedia/NuvioDesktop): one patch directory
(`patches/<target>/`) and one workflow per target.

The binaries produced from this repository are **personal patched Nuvio builds that
honor Stremio-addon-provided skip segments (`behaviorHints.skipSegments`) over IntroDB**:
the addon publishes skip segments on the stream rows themselves, and the patched player
prefers them over the IntroDB lookup (falling back to IntroDB when the addon supplies none).

## Targets

| Target | Upstream | Patches | Workflow | Release assets |
| ------ | -------- | ------- | -------- | -------------- |
| tv | [NuvioMedia/NuvioTV](https://github.com/NuvioMedia/NuvioTV) | `patches/tv/` | [`build.yml`](.github/workflows/build.yml) | 4 per-ABI APKs |
| mobile | [NuvioMedia/NuvioMobile](https://github.com/NuvioMedia/NuvioMobile) | `patches/mobile/` | [`build-mobile.yml`](.github/workflows/build-mobile.yml) | 4 per-ABI APKs |
| desktop | [NuvioMedia/NuvioDesktop](https://github.com/NuvioMedia/NuvioDesktop) | `patches/desktop/` | [`build-desktop.yml`](.github/workflows/build-desktop.yml) | Windows MSI |

Every target publishes under the **exact upstream tag**, release title **`<tag> (patched)`**.

## How it works

1. [`build.yml`](.github/workflows/build.yml) (tv) runs on a 6-hour cron and via manual
   dispatch; [`build-mobile.yml`](.github/workflows/build-mobile.yml) (mobile) and
   [`build-desktop.yml`](.github/workflows/build-desktop.yml) (desktop) run via manual
   dispatch (their 6-hour cron lands together with their patch series).
2. The target tag is the dispatched `upstream_tag` input, else the **latest non-draft
   release** of that target's upstream repo (prereleases included — our releases mirror
   the upstream flags); if this repo already has a release with that tag the run exits
   successfully without building (a dispatched tag/revision forces a rebuild).
3. The upstream repo is cloned at that tag (depth 1; desktop additionally pulls the
   LFS-backed Windows player runtime) and every `patches/<target>/*.patch` is applied
   **in order** with `git am --3way`. If application fails, CI files an issue and exits —
   the last good release stays published and **the installed old build keeps working;
   that is the designed outcome**.
4. The upstream `versionCode` is parsed **before** the patches (patch 0002 rewrites that
   line); the Android builds (tv, mobile) run their targeted unit tests +
   `assembleFullRelease` with `-PpatchVersionCode=(upstream x 100 + revision)`, and the
   desktop build packages the Windows MSI (`packageReleaseMsi`).
5. tv/mobile APKs are renamed so `AbiSelector` can match them (device ABI string in the
   file name, else `universal`); the patched artifacts are published with
   `gh release create` under the **exact upstream tag**, with the prerelease flag
   mirroring upstream.

## Versioning

- Android targets (tv, mobile): `versionCode = upstream versionCode x 100 + patch
  revision` (e.g. upstream `1085` with patch revision `1` -> `108501`). The desktop MSI
  has no `versionCode`; its `REVISION` only tracks the patch series.
- The per-target patch revision lives in `patches/<target>/REVISION` (the `patch_rev`
  dispatch input overrides it; a missing file falls back to `1`).
- `versionName` stays untouched — the in-app updater compares versions against *this*
  repo's releases, so **release tags mirror upstream tags EXACTLY** (updater
  compatibility).
- Patch `0002` redirects each target's in-app updater at this repository: tv via the
  `GITHUB_OWNER`/`GITHUB_REPO` build config (`-PnuvioGithubOwner`/`-PnuvioGithubRepo`),
  mobile via its `AppUpdaterRepository` URL literal, and desktop via
  `AppUpdaterPlatform.desktop.kt`'s `releaseSource` (`GrzegorzWalewski/nuviotv-patches`).
  Releases here are shared across targets, so the desktop updater scans the eligible
  releases for one carrying a matching Windows MSI instead of only looking at the newest
  one (a TV/mobile release on top of the list would otherwise hide a desktop update).
- **Re-running a tag rebuilds the release in place** (the old release is deleted and
  recreated): re-install the APK/MSI manually.

## Installing — beside the official app

Patch `0002` adds `applicationIdSuffix ".tvp"` to the **FULL** flavor only: the patched
build lives at `com.nuvio.tv.tvp` (upstream's full flavor is `com.nuvio.tv`) while the
playstore flavor stays `com.nuvo.app`.
The patched APK is also signed with a different key, so it installs **beside** the
official app instead of replacing it.

The mobile target works the same way (patch `0002` gives the patched phone build its own
application id, so it installs beside the official app); the desktop target ships a
Windows MSI.

## Secrets & runtime credentials

The workflows need secrets to **build and sign**, and the **same runtime `BuildConfig`
values the official APK ships** to make login/sync work. Those runtime values are
**public**: upstream bakes them as compiled string constants into every shipped APK, and
this repo harvests them from the official APK of the release tag (see
*Re-harvesting credentials* below).

**Signing** (repo secrets; gradle defaults verified in upstream
`app/build.gradle.kts:123-130` and the `signingConfigs` release block ~`:222`).
The **same keystore signs the tv and mobile patched builds** (same `NUVIO_RELEASE_*`
mechanism); the desktop MSI build needs no keystore:

| Name | Where | Required | Meaning |
| ---- | ---- | -------- | ------- |
| `NUVIO_KEYSTORE_BASE64` | secret | **yes** | base64 of the release keystore; decoded to `nuviotv.jks` at the clone root (= `../nuviotv.jks` relative to `app/`) |
| `NUVIO_RELEASE_STORE_FILE` | secret | no | signing store file (gradle default `../nuviotv.jks` relative to `app/`) |
| `NUVIO_RELEASE_KEY_ALIAS` | secret | no | signing key alias (gradle default `nuviotv`) |
| `NUVIO_RELEASE_KEY_PASSWORD` | secret | no | key password (gradle default `815787`) |
| `NUVIO_RELEASE_STORE_PASSWORD` | secret | no | store password (gradle default `815787`) |

**Runtime `BuildConfig` values** (harvested from the official APK, stored as repo
secrets except `INTRODB_API_URL` which is a variable):

`INTRODB_API_URL`, `NUVIO_SUPABASE_URL`, `NUVIO_SUPABASE_ANON_KEY`,
`NUVIO_SUPABASE_FALLBACK_URL`, `TMDB_API_KEY`, `TRAKT_CLIENT_ID`,
`TRAKT_CLIENT_SECRET`, `SIMKL_CLIENT_ID`, `MDBLIST_CLIENT_ID`, `TRAILER_API_URL`,
`IMDB_RATINGS_API_BASE_URL`, `AVATAR_PUBLIC_BASE_URL`,
`UNIQUE_CONTRIBUTIONS_BASE_URL`, `PREMIUMIZE_CLIENT_ID`, `SPONSOR_NAMES`.

The workflows write them into `local.properties`/`local.dev.properties` with
`${VAR:-<gradle default>}` fallbacks mirroring upstream's `app/build.gradle.kts`
defaults, so the patched build bakes in exactly the values the official build does.

**Deliberately not set:** `SENTRY_DSN` (patched-app crashes must not reach the upstream
Sentry project) and `GITHUB_OWNER`/`GITHUB_REPO` (the in-app updater intentionally
points at this repo for updates). `TRAKT_API_URL`, `TRAKT_REDIRECT_URI`,
`TV_LOGIN_WEB_BASE_URL`, `DEVICE_LOGIN_WEB_BASE_URL`, `SUPPORTERS_API_BASE_URL` and
`SUPPORT_URL` need no entries either: their gradle defaults already equal the official
values, and keys absent from `local.properties` fall back to those defaults.

### Re-harvesting credentials

If upstream rotates a credential, re-harvest from the official APK of the tag:

```bash
gh release download <tag> --repo NuvioMedia/NuvioTV --pattern "app-full-arm64-v8a-release.apk" --dir <tmp>
python tools/extract_buildconfig.py <tmp>/app-full-arm64-v8a-release.apk
```

then re-set the affected repo secrets (`gh secret set <NAME> --body '<value>'`,
`gh variable set INTRODB_API_URL --body '<value>'`) and re-dispatch the build. R8
inlines the `BuildConfig` constants into their use sites, so the extractor scans the
`classes*.dex` string pools (URLs/JWTs/keys are directly readable) and falls back to a
full string-pool dump when the class survives un-inlined.

## Limitations

- **Supabase account login / cloud sync work** in these builds: they bake in the same
  public runtime values the official APK ships (harvested from its compiled
  `BuildConfig`); only `SENTRY_DSN` is intentionally left empty.
- The **desktop** target builds **Windows x64 MSIs only** — macOS and Linux are
  deliberately not built.
- The **usenet link-cache variant is covered by the refill** from patch `0001` (skip
  segments ride along in the cached link and refill the store on replay).

## GPL-3.0

NuvioTV is licensed under the **GPL-3.0**, and the APKs published from this repo are
**derivatives** of it. The `patches/<target>/*.patch` series applied with `git am` on
the tagged upstream source is the **complete corresponding source** for every binary
release: clone
upstream at the release tag, `git am` these patches, and the release's source tree is
reproduced exactly. There is no additional proprietary component.