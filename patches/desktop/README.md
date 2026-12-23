# Patch series

`git format-patch` mails, applied **in lexical order** with `git am --3way` on top of an
upstream NuvioDesktop release tag. Series basis: tag `0.1.45-beta` (HEAD `1d282e566d35438e20906bf5e71ac8cabef03797`).

## 0001-addon-skip-segments.patch — read skip segments from the addon stream behaviorHints

Same feature set as the tv/mobile series: Stremio addons can attach skip segments to
stream rows (`behaviorHints.skipSegments` as `{type,start,end}` in seconds); the patched
player prefers them over IntroDB lookups. The segments land in the `StreamModels`/
`StreamParser` behaviorHints block and feed the desktop player skip path.

## 0002-build-identity.patch — build identity for a patched distribution

`composeApp/build.gradle.kts` (+18/-6), `AppUpdaterPlatform.desktop.kt` (+4/-2),
`AppUpdaterRepository.kt` (+1/-6) and `AppUpdaterRepositoryTest.kt` (+25),
4 files changed (+48/-14):

- `packageName`/`menuGroup` become `NuvioP` — the patched build installs **beside** the
  official app
- new `windowsMsiUpgradeUuid` `9e44d579-6bdb-4955-b9d9-7d111ccb6774` (never collides
  with upstream's upgrade identity)
- the MSI output name becomes `NuvioP`; the display version gets a `" (patched)"` suffix
- the app JAR name is **not** changed (`composeApp-desktop-*.jar`, same as upstream CI)
- `AppUpdaterPlatform.desktop.kt`'s `releaseSource` is repointed to
  `GrzegorzWalewski`/`nuviotv-patches` so the in-app updater polls this repo's releases
  instead of upstream's (see *Updater note*)
- `AppUpdaterRepository.kt`: `selectUpdate()` no longer stops at the newest
  `ALL_RELEASES` release — it scans **all** eligible releases until one carries an asset
  matching the desktop selector (`.msi`/`.exe`), because releases in the shared patch
  repo may be TV/mobile-only
- `AppUpdaterRepositoryTest.kt`: regression test for exactly that — a newest
  TV/mobile-only release followed by an older desktop release must still resolve the
  desktop release's MSI

## 0003-installer-identity.patch — accept the NuvioP installer identity in MSI preparation

Upstream's `prepare-msi.ps1` (untouched by 0001/0002) hardcodes the official identity in
two places, so `:composeApp:packageReleaseMsi` fails against the 0002 build identity:

- the `UpgradeCode` assert expected upstream's `{395990EE-9B8A-3548-922C-E7A23A495B8D}`
  while the patched MSI ships the 0002 `windowsMsiUpgradeUuid` `9e44d579-6bdb-4955-b9d9-7d111ccb6774`
  — desktop rebuild run 51278651703 aborted with exit code 1 on upstream `0.1.45-beta`
- the `RejectSharedFolder` custom action only accepted an install dir containing `\Nuvio\`
  and pointed the user at the official folder — with the patched default
  `C:\Program Files\NuvioP` every NuvioP install would have been rejected at install time

Both now accept the NuvioP identity; every other safety check in the script is untouched.

## REVISION semantics

`REVISION` is the patch-series revision (currently `4`). The Windows MSI has no Android
`versionCode`, so the revision is currently unused for the MSI — it is kept for symmetry
with the tv/mobile series and shows up in the release notes.

## Updater note

The desktop app **does** have a Windows in-app updater (GitHub Releases, single
`ALL_RELEASES` channel). The patched source points it at this repository; tags mirror
upstream's exactly and the patched MSI matches the Windows asset selector. Because
releases are shared across targets, the updater **skips releases without a matching
desktop installer** and resolves the newest release that carries one — a fresh TV or
mobile release on top of the list does not hide a pending desktop update. The
`" (patched)"` display version still compares numerically through
`VersionUtils.isRemoteNewerLegacy`, so the suffix does not block update detection.

## Upstream-drift hotspots

These files change actively upstream; expect `git am --3way` to need a rebase here as
upstream moves. When application fails in CI an issue is filed automatically — rebase
the series in this repo, bump `REVISION`, and re-dispatch. CI applies the series onto
release tags, so drift is expected and tolerated by design (the last good release stays
published and the installed old build keeps working).

- `StreamParser` / `StreamModels`
- `PlayerScreenRuntimeEffects` — the skip-segment fetch
- `ExternalPlayerLaunchCoordinator` — `resolveSkipSegmentsJson`
- `composeApp/build.gradle.kts` — the `nativeDistributions` block
- `AppUpdaterPlatform.desktop.kt` — the updater `releaseSource`
- `AppUpdaterRepository.kt` — the shared-repo `ALL_RELEASES` release scan
- `AppUpdaterRepositoryTest.kt` — the shared-repo updater regression test

## Known-good test task names

`:composeApp:desktopTest --tests "com.nuvio.app.features.streams.AddonSkipSegmentStoreTest"`
`--tests "com.nuvio.app.features.streams.AddonSkipSegmentsParsingTest"` — last verified green
against tag `0.1.42-alpha` (11 + 6 tests); no `-x` exclusions needed (the WebView2 SDK +
LFS runtimes are present in CI).

The general rebase procedure is documented in [`patches/tv/README.md`](../tv/README.md).