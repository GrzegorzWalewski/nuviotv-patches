# Patch series

`git format-patch` mails, applied **in lexical order** with `git am --3way` on top of an
upstream NuvioDesktop release tag. Series basis: tag `0.1.42-alpha` (HEAD `61ffbf9`).

## 0001-addon-skip-segments.patch — read skip segments from the addon stream behaviorHints

Same feature set as the tv/mobile series: Stremio addons can attach skip segments to
stream rows (`behaviorHints.skipSegments` as `{type,start,end}` in seconds); the patched
player prefers them over IntroDB lookups. The segments land in the `StreamModels`/
`StreamParser` behaviorHints block and feed the desktop player skip path.

## 0002-build-identity.patch — build identity for a patched distribution

- `packageName`/`menuGroup` become `NuvioP` — the patched build installs **beside** the
  official app
- new `windowsMsiUpgradeUuid` `9e44d579-6bdb-4955-b9d9-7d111ccb6774` (never collides
  with upstream's upgrade identity)
- the MSI output name becomes `NuvioP`; the display version gets a `" (patched)"` suffix
- the app JAR name is **not** changed (`composeApp-desktop-*.jar`, same as upstream CI)

## REVISION semantics

`REVISION` is the patch-series revision (currently `1`). The Windows MSI has no Android
`versionCode`, so the revision is currently unused for the MSI — it is kept for symmetry
with the tv/mobile series and shows up in the release notes.

## Updater note

There is no Windows auto-updater: upstream ships zsync AppImage updates on Linux only,
so the patched MSI never self-updates — installs are always by hand from the releases.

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

## Known-good test task names

`:composeApp:desktopTest --tests "com.nuvio.app.features.streams.AddonSkipSegmentStoreTest"`
`--tests "com.nuvio.app.features.streams.AddonSkipSegmentsParsingTest"` — verified green
against tag `0.1.42-alpha` (11 + 6 tests); no `-x` exclusions needed (the WebView2 SDK +
LFS runtimes are present in CI).

The general rebase procedure is documented in [`patches/tv/README.md`](../tv/README.md).