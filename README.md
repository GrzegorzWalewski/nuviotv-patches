# nuviotv-patches

Personal patch series + release pipeline for
[NuvioTV](https://github.com/NuvioMedia/NuvioTV).

The binaries produced from this repository are **personal patched NuvioTV builds that
honor Stremio-addon-provided skip segments (`behaviorHints.skipSegments`) over IntroDB**:
the addon publishes skip segments on the stream rows themselves, and the patched player
prefers them over the IntroDB lookup (falling back to IntroDB when the addon supplies none).

## How it works

1. [`build.yml`](.github/workflows/build.yml) runs on a 6-hour cron and via manual dispatch.
2. The target tag is the dispatched `upstream_tag` input, else the **latest non-draft
   release** of `NuvioMedia/NuvioTV` (prereleases included — our releases mirror the
   upstream flags); if this repo already has a release with that tag the run exits
   successfully without building (a dispatched tag/revision forces a rebuild).
3. NuvioTV is cloned at that tag (depth 1) and every `patches/*.patch` is applied **in
   order** with `git am --3way`. If application fails, CI files an issue and exits — the
   last good release stays published and **the installed old build keeps working; that is
   the designed outcome**.
4. The upstream `versionCode` is parsed **before** the patches (patch 0002 rewrites that
   line) and the build runs as `:app:testFullReleaseUnitTest :app:assembleFullRelease`
   with `-PpatchVersionCode=(upstream x 100 + revision)`.
5. APKs are renamed so `AbiSelector` can match them (device ABI string in the file name,
   else `universal`) and published with `gh release create` under the **exact upstream
   tag**, with the prerelease flag mirroring upstream.

## Versioning

- `versionCode = upstream versionCode x 100 + patch revision`
  (e.g. upstream `1085` with patch revision `1` -> `108501`).
- `versionName` stays untouched — the in-app updater compares versions against *this*
  repo's releases, so **release tags mirror upstream tags EXACTLY** (updater
  compatibility).
- Patch `0002` redirects the updater's `GITHUB_OWNER`/`GITHUB_REPO` build config here via
  `-PnuvioGithubOwner`/`-PnuvioGithubRepo`.
- **Re-running a tag rebuilds the release in place** (the old release is deleted and
  recreated): re-install the APK manually.

## Installing — beside the official app

Patch `0002` adds `applicationIdSuffix ".tvp"` to the **FULL** flavor only: the patched
build lives at `com.nuvo.app.tvp` while the playstore flavor stays `com.nuvo.app`. The
patched APK is also signed with a different key, so it installs **beside** the official
app instead of replacing it.

## Secrets

The workflow reads repo secrets/variables only to build and sign; nothing here talks to
upstream infrastructure.

| Name | Where | Required | Meaning |
| ---- | ---- | -------- | ------- |
| `NUVIO_KEYSTORE_BASE64` | secret | **yes** | base64 of the release keystore; decoded to `nuviotv.jks` at the clone root (= `../nuviotv.jks` relative to `app/`) |
| `NUVIO_RELEASE_STORE_FILE` | secret | no | signing store file (gradle default `../nuviotv.jks` relative to `app/`) |
| `NUVIO_RELEASE_KEY_ALIAS` | secret | no | signing key alias (gradle default `nuviotv`) |
| `NUVIO_RELEASE_KEY_PASSWORD` | secret | no | key password (gradle default `815787`) |
| `NUVIO_RELEASE_STORE_PASSWORD` | secret | no | store password (gradle default `815787`) |
| `INTRODB_API_URL` | variable | no | defaults to `https://api.introdb.app` |
| `TMDB_API_KEY` | secret | no | optional |
| `TRAKT_*` / `SIMKL_*` / `NUVIO_SUPABASE_*` | secrets | no | written into `local.properties`/`local.dev.properties` as **empty placeholders** |

**Only `NUVIO_KEYSTORE_BASE64` and the `NUVIO_RELEASE_*` passwords are meaningful.**
The rest are placeholders the build accepts; the gradle defaults (store file
`../nuviotv.jks` relative to `app/`, alias `nuviotv`, passwords `815787`) were verified
in upstream `app/build.gradle.kts:123-130` (release signing values, read from
`NUVIO_RELEASE_*` env vars) and the `signingConfigs` release block (~`:222`).

## Limitations

- **Supabase account login / cloud sync are degraded** in these builds: the real values
  live in upstream's gitignored `local.properties`/`local.dev.properties`; this pipeline
  ships **empty placeholders and does not harvest credentials**.
- The **desktop (NuvioDesktop) and phone (NuvioMobile) ports** of this patch series are
  **future work**; only the NuvioTV (Android) app is patched here.
- The **usenet link-cache variant is covered by the refill** from patch `0001` (skip
  segments ride along in the cached link and refill the store on replay).

## GPL-3.0

NuvioTV is licensed under the **GPL-3.0**, and the APKs published from this repo are
**derivatives** of it. The `patches/*.patch` series applied with `git am` on the tagged
upstream source is the **complete corresponding source** for every binary release: clone
upstream at the release tag, `git am` these patches, and the release's source tree is
reproduced exactly. There is no additional proprietary component.